import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter

from common import DATA, EXPECTED_QUERIES, OUTPUT, digest, read_rows, write_json, write_rows
from rewrite import CodexError, WORKERS, answer_rows, ask, batches, settings_record
from search.constraints import parse_constraints
from search.llm_understanding import MAX_MESSAGE_CHARS, PROMPT, Understanding, build
from search.needs import prompt_lines


UNDERSTANDING_ATTEMPTS = 2
INPUTS = {"vi": ("vietnamese_posts.jsonl", "vietnamese_queries.jsonl"),
          "en": ("english_posts.jsonl", "english_queries.jsonl")}
BATCH_INSTRUCTIONS = """

Apply the preceding web prompt separately to each <question> block below, with no context shared between blocks.
The id labels identify results and are not part of the shopper message. Use no files or tools. Return only a JSON
object with this shape: {"rows":[{"id":"input id","answer":{...all web prompt keys...}}]}.
"""


def batch_prompt(chunk):
    blocks = []
    for row in chunk:
        payload = json.dumps({"message": row["question"][:MAX_MESSAGE_CHARS], "previous": []},
                             ensure_ascii=False).replace("<", r"\u003c")
        blocks.append(f'ID: {row["id"]}\n<question>\n{payload}\n</question>')
    return PROMPT.format(needs=prompt_lines()) + BATCH_INSTRUCTIONS + "\n\n".join(blocks)


def build_query(row, raw, brands, reason):
    if isinstance(raw, dict) and raw:
        try:
            result = build(raw, row["question"], brands)
        except (ValueError, KeyError, IndexError, TypeError, AttributeError, OverflowError) as error:
            reason = f"build:{type(error).__name__}"
        else:
            return result, None
    parsed = parse_constraints(row["question"], brands)
    return Understanding(parsed, source="rules"), reason or "missing_answer"


def understand():
    started = perf_counter()
    raw_folder = OUTPUT / "raw/understanding"
    paths = [DATA / filename for pair in INPUTS.values() for filename in pair]
    queries = []
    brands = {}
    for language, (posts_name, queries_name) in INPUTS.items():
        brands[language] = [row["brand"] for row in read_rows(DATA / posts_name)]
        source = list(read_rows(DATA / queries_name))
        if Counter(row["part"] for row in source) != EXPECTED_QUERIES:
            raise ValueError(f"Incomplete query input: {language}")
        for row in source:
            queries.append({"id": f"{language}:{row['query_id']}", "language": language,
                            "query_id": row["query_id"], "part": row["part"], "group": row["group"],
                            "item_id": row["item_id"], "question": row["query"]})

    answers = {}
    reasons = {}
    for attempt in range(1, UNDERSTANDING_ATTEMPTS + 1):
        pending = [row for row in queries if row["id"] not in answers]
        fill = [row for row in queries if row["id"] in answers]

        def handle(chunk):
            try:
                result = answer_rows(ask(batch_prompt(chunk), raw_folder, attempt))
            except CodexError as error:
                print(f"Understanding: {error}", flush=True)
                return chunk, {}, "cli_failure"
            return chunk, result, "missing_answer"

        with ThreadPoolExecutor(max_workers=WORKERS) as pool:
            for chunk, result, reason in pool.map(handle, batches(pending, fill)):
                for row in chunk:
                    row_id = row["id"]
                    if row_id in answers:
                        continue
                    raw = result.get(row_id, {}).get("answer")
                    if isinstance(raw, dict) and raw:
                        answers[row_id] = raw
                    else:
                        reasons[row_id] = reason
                print(f"Understanding attempt {attempt}: {len(answers)}/{len(queries)} answers", flush=True)

    rows = []
    for row in queries:
        row_id = row["id"]
        raw = answers.get(row_id)
        result, fallback = build_query(row, raw, brands[row["language"]], reasons.get(row_id))
        rows.append({**row, "query": result.search_text or row["question"],
                     "constraints": result.constraints, "source": result.source, "fallback": fallback,
                     "intent": result.intent, "needs": result.needs, "raw": raw})
    write_rows(OUTPUT / "understanding.jsonl", rows)
    coverage = {}
    for language in INPUTS:
        for part in EXPECTED_QUERIES:
            selected = [row for row in rows if row["language"] == language and row["part"] == part]
            coverage[f"{language}:{part}"] = dict(Counter(row["fallback"] or "llm" for row in selected))
    write_json(OUTPUT / "understanding.json", {
        **settings_record(), "input_sha256": {path.name: digest(path) for path in paths}, "coverage": coverage,
        "prompt_sha256": digest(raw_folder / "web_prompt.txt"), "seconds": perf_counter() - started,
    })


if __name__ == "__main__":
    from common import write_text

    write_text(OUTPUT / "raw/understanding/web_prompt.txt", PROMPT.format(needs=prompt_lines()))
    understand()
