import base64
import binascii
import json
import os
from contextlib import asynccontextmanager
from datetime import datetime
from hmac import compare_digest
from time import monotonic
from typing import Annotated, Literal

from fastapi import FastAPI, Query, Request, Response
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field, FiniteFloat, field_validator

from assistant.answers import TemplateAnswerGenerator, answer_results
from assistant.knowledge import find_passages, is_question, quoted_answer, source_line, split_passages
from assistant.llm import LLMAnswerGenerator, LLMFailure
from assistant.smalltalk import small_talk
from listing.price import PriceEstimator
from recommend.recommender import REASON_BASIS, ContentRecommender
from search.constraints import parse_constraints, removed_constraints
from search.embeddings import Embeddings
from search.encoders import EncoderConfig
from search.follow_up import SessionText
from search.image_files import MAX_IMAGE_BYTES, ImageFetcher
from search.llm_understanding import LLMUnderstander, Understanding
from search.ranking import rank_posts
from search.retrieval import BM25Retriever, VectorRetriever, category_matches
from settings import RankingConfig
from store import Store


DEFAULT_DB_PATH = "ai.sqlite3"
DEFAULT_LIMIT = 10
MAX_LIMIT = 100
MAX_SQLITE_INTEGER = 2**63 - 1
CHAT_BUDGET_SECONDS = 15
MAX_IMAGE_BASE64 = (MAX_IMAGE_BYTES + 2) // 3 * 4
IMAGE_UNAVAILABLE = "image_unavailable"
NO_GUIDE_ANSWER = ("Mình chưa có hướng dẫn cho câu hỏi này. Bạn thử hỏi theo cách khác, "
                   "hoặc nhờ mình tìm sản phẩm theo nhu cầu nhé.")
RANKING_HEADER = "X-Ranking-Version"
Id = Annotated[int, Field(gt=0, le=MAX_SQLITE_INTEGER)]
Limit = Annotated[int, Field(ge=1, le=MAX_LIMIT)]
SpecValue = str | bool | int | FiniteFloat | None


class PostPayload(BaseModel):
    title: str | None = None
    description: str | None = None
    categorySlug: str | None = None
    brand: str | None = None
    model: str | None = None
    price: Annotated[int, Field(ge=0, le=MAX_SQLITE_INTEGER)] | None = None
    condition: str | None = None
    conditionPercent: int | None = None
    specs: dict[str, SpecValue] = Field(default_factory=dict)
    location: str | None = None
    imageUrls: list[str] = Field(default_factory=list)
    status: str
    visibility: str
    authorId: Id | None = None
    updatedAt: datetime | None = None
    groupId: Id | None = None
    groupPrivacy: str | None = None

    def is_indexable(self) -> bool:
        public_group = (
            self.groupPrivacy == "PUBLIC" if self.groupId is not None
            else self.groupPrivacy in (None, "PUBLIC")
        )
        return self.status == "AVAILABLE" and self.visibility == "PUBLIC" and public_group


class EventPayload(BaseModel):
    userId: Id
    postId: Id
    type: Literal["VIEW", "SAVE", "UNSAVE", "COMMENT", "MESSAGE", "LIKE", "UNLIKE"]


class SearchPayload(BaseModel):
    query: str
    userId: Id | None = None
    limit: Limit = DEFAULT_LIMIT


class SearchRecordPayload(BaseModel):
    userId: Id
    query: str = Field(default="", max_length=200)
    categorySlug: str | None = Field(default=None, max_length=50)


class DocumentPayload(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1, max_length=100_000)


class DocumentIds(BaseModel):
    ids: list[Id] = Field(max_length=10_000)


class ChatPayload(BaseModel):
    userId: Id
    sessionId: str = Field(min_length=1)
    message: str
    # A picture to search by, in base64. The caller has already checked and shrunk it; it is never stored here.
    image: str | None = Field(default=None, max_length=MAX_IMAGE_BASE64)

    @field_validator("image")
    @classmethod
    def image_is_base64(cls, value):
        if value is None:
            return None
        try:
            data = base64.b64decode(value, validate=True)
        except (binascii.Error, ValueError):
            raise ValueError("image must be base64") from None
        if not 0 < len(data) <= MAX_IMAGE_BYTES:
            raise ValueError("image is empty or larger than the byte limit")
        return value


class PricePayload(BaseModel):
    categorySlug: str = Field(max_length=50)
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=10000)
    brand: str | None = Field(default=None, max_length=100)
    model: str | None = Field(default=None, max_length=150)
    condition: str | None = Field(default=None, max_length=20)
    conditionPercent: Annotated[int, Field(ge=0, le=100)] | None = None
    specs: dict[str, SpecValue] = Field(default_factory=dict, max_length=30)


def _sse(event: str, data) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def _stream(events) -> StreamingResponse:
    return StreamingResponse(
        events, media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


def _guide_answer(provider, message: str, passages: list[dict], deadline: float) -> StreamingResponse:
    """The same events as a listing answer, with no constraints, listings or listing evidence."""

    async def stream():
        yield _sse("constraints", [])
        yield _sse("results", [])
        mode, warnings, answer = "knowledge", [], None
        if provider is not None:
            try:
                explained = await provider.explain(message, passages, deadline)
            except LLMFailure as failure:
                warnings.append(failure.warning)
            except Exception:
                # Exceptions may contain provider data or credentials.
                warnings.append("llm_provider_error")
            else:
                mode = "knowledge_llm"
                # quoting a passage the model judged off the point would only mislead
                answer = NO_GUIDE_ANSWER if explained is None else f"{explained}\n\n{source_line(passages)}"
        yield _sse("token", {"text": answer or quoted_answer(passages)})
        yield _sse("evidence", [])
        yield _sse("done", {"mode": mode, "warnings": warnings})

    return _stream(stream())


def _fixed_answer(text: str, mode: str) -> StreamingResponse:
    """A reply that needs no search: the same events with nothing but the text."""
    events = (("constraints", []), ("results", []), ("token", {"text": text}), ("evidence", []),
              ("done", {"mode": mode, "warnings": []}))
    return _stream(_sse(event, data) for event, data in events)


def _search_data(app: FastAPI):
    embeddings = app.state.embeddings
    models = embeddings.model_keys() if embeddings.status() == "ready" else {}
    return app.state.store.search_data(models)


def _rank(app: FastAPI, posts, vectors, query, constraints, limit, photo=None):
    eligible = {post_id: post for post_id, post in posts.items() if category_matches(post, constraints)}
    embeddings = app.state.embeddings
    deadline = monotonic() + embeddings.config.query_budget

    def vector_channel(name, rows):
        return VectorRetriever(
            [row for row in rows if row[0] in eligible],
            lambda text: embeddings.embed_query(name, text, deadline),
        )

    channels = {name: vector_channel(name, rows) for name, rows in vectors.items()}
    if photo is not None and "image" in vectors:
        # The shopper's picture against the listing photos: a second channel over the same vectors as "image".
        channels["photo"] = VectorRetriever([row for row in vectors["image"] if row[0] in eligible], lambda _: photo)
    return rank_posts(eligible, BM25Retriever(eligible), query, constraints, limit, app.state.ranking, channels)


def _understand(app: FastAPI, message: str, posts, deadline: float, previous=()) -> Understanding:
    """What the shopper wants. The language model reads first; the hand-written parser steps in when it cannot."""
    brands = [post["brand"] for post in posts.values()]
    understander = app.state.understander
    if understander is not None and (result := understander.understand(message, brands, deadline, previous)) is not None:
        return result
    return Understanding(parse_constraints(message, brands), source="rules")


def create_app() -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.ranking = RankingConfig.load()
        app.state.prices = PriceEstimator.load()
        app.state.session_text = SessionText()
        app.state.store = Store(os.environ.get("AI_DB_PATH") or DEFAULT_DB_PATH)
        app.state.token = (os.environ.get("AI_SERVICE_TOKEN") or "").encode("utf-8")
        app.state.provider = LLMAnswerGenerator.from_environment(app.state.store)
        app.state.understander = LLMUnderstander.from_environment(app.state.store)
        mode = os.environ.get("AI_ENCODERS", "off")
        app.state.embeddings = Embeddings.create(
            EncoderConfig.load(), mode, ImageFetcher.from_environment() if mode == "local" else None,
        )
        try:
            yield
        finally:
            app.state.embeddings.close()

    app = FastAPI(title="TechMarket AI", lifespan=lifespan)

    @app.middleware("http")
    async def internal_token(request: Request, call_next):
        path = request.scope["path"]
        root = request.scope.get("root_path", "").rstrip("/")
        if root and path.startswith(root + "/"):
            path = path.removeprefix(root)
        if path == "/v1" or path.startswith("/v1/"):
            expected = app.state.token
            given = request.headers.get("X-AI-Token", "").encode("latin-1")
            if not expected:
                response = JSONResponse({"detail": "AI_SERVICE_TOKEN is not configured"}, status_code=503)
            elif not compare_digest(given, expected):
                response = JSONResponse({"detail": "Invalid X-AI-Token"}, status_code=401)
            else:
                response = await call_next(request)
        else:
            response = await call_next(request)
        response.headers[RANKING_HEADER] = app.state.ranking.version
        return response

    @app.get("/health")
    def health():
        embeddings = app.state.embeddings
        state = embeddings.status()
        provider = app.state.provider
        return {
            "status": "ok",
            "indexedPosts": app.state.store.count_posts(),
            "mode": "llm" if provider else "template",
            "model": provider.model if provider else None,
            "priceCategories": app.state.prices.categories(),
            "retrieval": {
                "channels": ["bm25", "text", "image"] if state == "ready" else ["bm25"],
                "models": {model.name: model.revision for model in embeddings.encoder.models.values()}
                if embeddings.encoder else {},
                "rankingVersion": app.state.ranking.version,
                "encoderStatus": state,
            },
        }

    @app.put("/v1/posts/{postId}", status_code=204)
    def put_post(postId: Id, post: PostPayload):
        if post.is_indexable():
            app.state.embeddings.put_post(app.state.store, postId, post.model_dump(mode="json"))
        else:
            app.state.store.delete_post(postId)
        return Response(status_code=204)

    @app.delete("/v1/posts/{postId}", status_code=204)
    def delete_post(postId: Id):
        app.state.store.delete_post(postId)
        return Response(status_code=204)

    @app.post("/v1/documents/retain", status_code=204)
    def retain_documents(payload: DocumentIds):
        """A rebuild: documents no longer known to the caller are dropped."""
        app.state.store.retain_documents(payload.ids)
        return Response(status_code=204)

    @app.put("/v1/documents/{documentId}", status_code=204)
    def put_document(documentId: Id, document: DocumentPayload):
        app.state.store.put_document(documentId, document.title, split_passages(document.content))
        return Response(status_code=204)

    @app.delete("/v1/documents/{documentId}", status_code=204)
    def delete_document(documentId: Id):
        app.state.store.delete_document(documentId)
        return Response(status_code=204)

    @app.post("/v1/events", status_code=204)
    def record_event(event: EventPayload):
        app.state.store.record_event(event.userId, event.postId, event.type)
        return Response(status_code=204)

    @app.post("/v1/searches", status_code=204)
    def record_search(payload: SearchRecordPayload):
        """A search made outside the assistant (the keyword search page)."""
        brands = (post["brand"] for post in app.state.store.posts().values())
        constraints = parse_constraints(payload.query, brands)
        if payload.categorySlug and not any(item["name"] == "category" for item in constraints):
            constraints.insert(0, {"name": "category", "operator": "eq", "value": payload.categorySlug})
        app.state.store.record_search(payload.userId, constraints)
        return Response(status_code=204)

    @app.post("/v1/search")
    def search(payload: SearchPayload):
        posts, vectors = _search_data(app)
        constraints = parse_constraints(payload.query, (post["brand"] for post in posts.values()))
        results = _rank(app, posts, vectors, payload.query, constraints, payload.limit)
        if payload.userId is not None:
            app.state.store.record_search(payload.userId, constraints)
        return {"constraints": constraints, "results": results}

    @app.get("/v1/recommendations")
    def recommendations(userId: Annotated[int, Query(gt=0, le=MAX_SQLITE_INTEGER)],
                        limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = DEFAULT_LIMIT):
        recommender = ContentRecommender(
            app.state.store, app.state.embeddings.model_keys(), app.state.ranking.recommendation,
        )
        return {
            "results": [
                {"postId": post_id, "score": score, "reason": reason, "basis": REASON_BASIS[reason]}
                for post_id, score, reason in recommender.recommend(userId, limit)
            ]
        }

    @app.post("/v1/price-estimate")
    def price_estimate(payload: PricePayload):
        return app.state.prices.estimate(payload.model_dump())

    @app.post("/v1/chat")
    def chat(payload: ChatPayload):
        deadline = monotonic() + CHAT_BUDGET_SECONDS
        # A picture means the shopper is searching, so neither a greeting nor a how-to answer replaces the search.
        with_photo = payload.image is not None
        # A greeting is not a search and leaves the shopper's constraints as they are.
        if not with_photo and (reply := small_talk(payload.message)):
            return _fixed_answer(reply, "greeting")
        posts, vectors = _search_data(app)
        understood = _understand(app, payload.message, posts, deadline,
                                 app.state.store.session_constraints(payload.userId, payload.sessionId))
        new = understood.constraints
        # The model says whether this is a how-to question; without it, the hand-written rule guesses.
        guide = understood.intent == "guide" if understood.intent else is_question(payload.message, new)
        # A how-to question is answered before it can change what the shopper is looking for.
        if not with_photo and guide and (
            passages := find_passages(app.state.store.passages(), payload.message)
        ):
            return _guide_answer(app.state.provider, payload.message, passages, deadline)
        photo = app.state.embeddings.embed_photo(base64.b64decode(payload.image), deadline) if with_photo else None
        removed = removed_constraints(payload.message) | understood.drop
        if understood.clear_all:
            removed |= {"*"}
        constraints = app.state.store.merge_constraints(payload.userId, payload.sessionId, new, removed)
        # A short follow-up is searched together with what the shopper described before.
        text = app.state.session_text.query(
            payload.userId, payload.sessionId, understood.search_text or payload.message, new, removed, constraints,
        )
        results = _rank(app, posts, vectors, text, constraints, DEFAULT_LIMIT, photo)
        app.state.store.record_search(payload.userId, constraints)
        items = answer_results(posts, results)
        provider = app.state.provider

        async def stream():
            yield _sse("constraints", constraints)
            yield _sse("results", results)
            mode, warnings = "template", []
            if with_photo and photo is None:
                # Words alone were searched, which the shopper should be told.
                warnings.append(IMAGE_UNAVAILABLE)
            tokens = None
            if provider is not None and items:
                try:
                    # The provider returns a complete, validated answer.
                    tokens = (await provider.generate(payload.message, items, deadline),)
                except LLMFailure as failure:
                    warnings.append(failure.warning)
                except Exception:
                    # Exceptions may contain provider data or credentials.
                    warnings.append("llm_provider_error")
                else:
                    mode = "llm"
            if tokens is None:
                tokens = TemplateAnswerGenerator().generate(payload.message, items)
            for token in tokens:
                yield _sse("token", {"text": token})
            yield _sse("evidence", [entry for item in items for entry in item.evidence])
            done = {"mode": mode, "warnings": warnings}
            if understood.source == "llm":
                done["understanding"] = "llm"
            yield _sse("done", done)

        return _stream(stream())

    return app


app = create_app()
