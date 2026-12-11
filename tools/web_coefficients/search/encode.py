import hashlib
import json
import os
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter, sleep
from urllib.parse import urlsplit

import httpx
import numpy as np

from common import DATA, OUTPUT, digest, read_json, read_rows, write_atomic, write_json
from search.embeddings import document_text
from search.encoders import EncoderConfig, LocalEncoder
from search.image_files import MAX_IMAGE_BYTES, open_image
from understand import INPUTS


DOWNLOAD_WORKERS = 12
DOWNLOAD_TIMEOUT_SECONDS = 20
DOWNLOAD_ATTEMPTS = 3
CHECKPOINT_SIZE = 64
IMAGE_HOST = "m.media-amazon.com"
IMAGE_SUFFIX = ".image"


def label(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def save_npz(path, **arrays):
    write_atomic(path, lambda handle: np.savez(handle, **arrays))


def download(client, url):
    target = DATA / "images" / f"{label(url)}{IMAGE_SUFFIX}"
    if target.is_file():
        return target, None
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.hostname != IMAGE_HOST:
        return None, "unexpected image origin"
    for attempt in range(DOWNLOAD_ATTEMPTS):
        try:
            with client.stream("GET", url) as response:
                if response.status_code in (403, 404, 410):
                    return None, f"HTTP {response.status_code}"
                response.raise_for_status()
                data = bytearray()
                for chunk in response.iter_bytes():
                    data.extend(chunk)
                    if len(data) > MAX_IMAGE_BYTES:
                        return None, "image exceeds web byte limit"
            with open_image(bytes(data)):
                pass
            write_atomic(target, lambda handle: handle.write(data))
            return target, None
        except httpx.HTTPError as error:
            if attempt + 1 == DOWNLOAD_ATTEMPTS:
                return None, f"{type(error).__name__}: {error}"
            sleep(attempt + 1)
        except (OSError, ValueError) as error:
            return None, f"{type(error).__name__}: {error}"
    raise AssertionError("download retry loop ended without a result")


def encode_values(role, values, encode, signature, *, missing=None, allow_missing=False):
    unique = list(dict.fromkeys(value for value in values if value is not None))
    folder = DATA / "vector_checkpoints" / signature / role
    vectors = {}
    for start in range(0, len(unique), CHECKPOINT_SIZE):
        chunk = unique[start:start + CHECKPOINT_SIZE]
        path = folder / f"{label(chr(0).join(chunk))}.npz"
        completed = {}
        if path.exists():
            with np.load(path, allow_pickle=False) as checkpoint:
                completed = dict(zip(checkpoint["sources"].tolist(), checkpoint["vectors"]))
        initial = len(completed)
        for value in chunk:
            if value in completed:
                continue
            try:
                vector = encode(value)
            except (OSError, ValueError) as error:
                if not allow_missing:
                    raise
                missing[value] = f"{type(error).__name__}: {error}"
                continue
            if vector is not None:
                completed[value] = vector
        if len(completed) > initial:
            save_npz(path, sources=np.asarray(list(completed), dtype=str), vectors=np.stack(list(completed.values())))
        vectors.update(completed)
        print(f"{role}: {min(start + CHECKPOINT_SIZE, len(unique))}/{len(unique)} processed; "
              f"{len(vectors)} vectors", flush=True)
    return vectors


def matrix(values, vectors):
    valid = np.asarray([value in vectors for value in values], dtype=bool)
    if not vectors:
        raise ValueError("No vectors were encoded for a required channel")
    width = len(next(iter(vectors.values())))
    features = np.zeros((len(values), width), dtype=np.float32)
    for index in np.flatnonzero(valid):
        features[index] = vectors[values[index]]
    return features, valid


def encode_all():
    started = perf_counter()
    understanding_path = OUTPUT / "understanding.jsonl"
    understood = list(read_rows(understanding_path))
    posts = {language: list(read_rows(DATA / posts_name))
             for language, (posts_name, _) in INPUTS.items()}
    photo_path = DATA / "photo_urls.json"
    photos = read_json(photo_path)
    image_urls = [row["imageUrls"][0] for row in posts["en"]]
    urls = list(dict.fromkeys([*image_urls, *photos.values()]))
    english_docs = [document_text(row) for row in posts["en"]]
    vietnamese_docs = [document_text(row) for row in posts["vi"]]
    query_texts = [row["query"] for row in understood]
    encoder = LocalEncoder(EncoderConfig.load().models)
    model_keys = {key: model.key for key, model in encoder.models.items()}
    signature = label(str(model_keys))
    print("Loading the three pinned web encoder models", flush=True)
    encoder.load()
    image_errors = {}
    with httpx.Client(timeout=DOWNLOAD_TIMEOUT_SECONDS, follow_redirects=False) as client:
        with ThreadPoolExecutor(max_workers=DOWNLOAD_WORKERS) as pool:
            pending = {url: pool.submit(download, client, url) for url in urls}

            def embed_image(url):
                path, error = pending[url].result()
                if path is None:
                    image_errors[url] = error
                    return None
                return encoder.embed_image(path.read_bytes())

            english_text = encode_values("english_document", english_docs, encoder.embed_document, signature)
            images = encode_values("image", urls, embed_image, signature, missing=image_errors, allow_missing=True)
        english_image, english_valid = matrix(image_urls, images)
        english_matrix, _ = matrix(english_docs, english_text)
        save_npz(DATA / "english_vectors.npz", ids=np.asarray([row["item_id"] for row in posts["en"]]),
                 post_ids=np.asarray([row["postId"] for row in posts["en"]]),
                 text=english_matrix, image=english_image, image_valid=english_valid)
        vietnamese_text = encode_values("vietnamese_document", vietnamese_docs, encoder.embed_document, signature)
        vi_matrix, _ = matrix(vietnamese_docs, vietnamese_text)
        vi_image, vi_valid = matrix([row["imageUrls"][0] for row in posts["vi"]], images)
        save_npz(DATA / "vietnamese_vectors.npz", ids=np.asarray([row["item_id"] for row in posts["vi"]]),
                 post_ids=np.asarray([row["postId"] for row in posts["vi"]]),
                 text=vi_matrix, image=vi_image, image_valid=vi_valid)

    text_queries = encode_values("query", query_texts, encoder.embed_query, signature)
    image_queries = encode_values("image_query", query_texts, encoder.embed_image_query, signature)
    query_matrix, _ = matrix(query_texts, text_queries)
    image_query_matrix, _ = matrix(query_texts, image_queries)
    photo_matrix, photo_valid = matrix([photos.get(row["item_id"]) for row in understood], images)
    save_npz(DATA / "query_vectors.npz", ids=np.asarray([row["id"] for row in understood]),
             text=query_matrix, image=image_query_matrix, photo=photo_matrix, photo_valid=photo_valid)
    write_json(OUTPUT / "encoding.json", {
        "models": {key: json.loads(value) for key, value in model_keys.items()},
        "input_sha256": {path.name: digest(path) for path in (understanding_path, photo_path,
                           *(DATA / pair[0] for pair in INPUTS.values()))},
        "unique_image_urls": len(urls), "english_main_images": int(english_valid.sum()),
        "vietnamese_main_images": int(vi_valid.sum()),
        "photo_queries": {f"{language}:{part}": sum(
            bool(valid) for row, valid in zip(understood, photo_valid)
            if row["language"] == language and row["part"] == part
        ) for language in INPUTS for part in ("validation", "test")},
        "image_errors": image_errors, "seconds": perf_counter() - started,
    })


if __name__ == "__main__":
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    encode_all()
