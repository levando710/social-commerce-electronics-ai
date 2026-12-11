import argparse
import ctypes
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from time import perf_counter

from common import DATA, OUTPUT, ROOT, read_json, read_rows, write_json, write_text


STAGES = (
    ("prepare", "prepare.py", (), "prepare.json"),
    ("translation", "rewrite.py", (), "translation.json"),
    ("understanding", "understand.py", (), "understanding.json"),
    ("encoding", "encode.py", (), "encoding.json"),
    ("equivalence", "evaluate.py", ("equivalence",), "equivalence.json"),
    ("tuning", "evaluate.py", ("tune",), "tuning.json"),
    ("test", "evaluate.py", ("test",), "test.json"),
)
LABELS = {
    "prepare": "Dựng danh mục", "translation": "Dịch tin đăng và câu validation",
    "understanding": "Phân tích câu hỏi", "encoding": "Mã hóa văn bản và ảnh",
    "equivalence": "Đối chiếu thứ tự với web", "tuning": "Chọn hệ số trên validation", "test": "Đánh giá test",
}
METRICS = ("ndcg@10", "recall@10", "mrr", "requirements_satisfied@10")
TEST_LABELS = {"search_vi": "Tìm kiếm tiếng Việt", "search_en": "Tìm kiếm tiếng Anh", "photo_vi": "Ảnh, tiếng Việt"}
SYNCHRONIZE = 0x00100000
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
WAIT_TIMEOUT = 0x00000102
WAIT_OBJECT_0 = 0
WAIT_MILLISECONDS = 30_000
WIN_PROCESS_NOT_FOUND = 87
WINDOWS_FRACTIONAL_SECONDS = re.compile(r"(\.\d{6})\d+(?=[+-])")


def artifact(name):
    path = OUTPUT / name
    return read_json(path) if path.exists() else None


def accepted(name):
    path = OUTPUT / "raw" / name / "accepted.jsonl"
    return sum(1 for _ in read_rows(path)) if path.exists() else 0


def number(value):
    return f"{value:.4f}" if value is not None else "—"


def seconds(value):
    return f"{value / 60:.1f} phút" if value is not None else "—"


def summary(status):
    manifests = {key: artifact(filename) for key, _, _, filename in STAGES}
    prepared = manifests["prepare"]
    listings, queries = accepted("listings"), accepted("validation_queries")
    lines = ["# Thực nghiệm hệ số tìm kiếm web", "", f"Cập nhật {datetime.now().astimezone():%Y-%m-%d %H:%M:%S %z}.", ""]
    if prepared:
        vi = prepared["vietnamese_by_category"]
        lines.extend([
            f"Danh mục gồm {prepared['english_items']:,} bài tiếng Anh và {prepared['vietnamese_items']:,} bài tiếng Việt. "
            f"Mẫu tiếng Việt giữ đủ {prepared['targets']:,} đích và gồm {vi['dien-thoai']:,} điện thoại, "
            f"{vi['laptop']:,} laptop và {vi['tai-nghe']:,} tai nghe. Seed là {prepared['seed']}.", "",
            f"Bản dịch đã qua kiểm tra số gồm **{listings:,}/3.000** tin đăng và **{queries:,}/300** câu validation. "
            f"Metadata có ảnh phụ cho {prepared['photo_queries']['validation']} câu validation và "
            f"{prepared['photo_queries']['test']} câu test.", "",
        ])
    current_stage = status.get("stage")
    lines.extend(["## Tiến độ và thời gian", "", "| Bước | Tình trạng | Thời gian |", "|---|---|---:|"])
    for key, _, _, _ in STAGES:
        entry = manifests[key]
        finished = bool(entry and (key != "tuning" or "chosen" in entry)
                        and (key != "equivalence" or entry["passed"]))
        if status.get("failure") and current_stage == key:
            stage_status = "Dừng do lỗi"
        elif finished:
            stage_status = "Hoàn tất"
        elif current_stage == key:
            stage_status = "Đang chạy"
        else:
            stage_status = "Chờ bước trước"
        elapsed = (entry or {}).get("seconds")
        if key == current_stage and status.get("started_at") and not finished:
            started = datetime.fromisoformat(WINDOWS_FRACTIONAL_SECONDS.sub(r"\1", status["started_at"]))
            elapsed = (datetime.now().astimezone() - started).total_seconds()
        lines.append(f"| {LABELS[key]} | {stage_status} | {seconds(elapsed)} |")
    if status.get("failure"):
        lines.extend(["", f"Lỗi ở bước {LABELS[current_stage]}. {status['failure']}"])
    if manifests["understanding"]:
        fallback = sum(count for counts in manifests["understanding"]["coverage"].values()
                       for key, count in counts.items() if key != "llm")
        lines.extend(["", f"Có {fallback} câu dùng bộ phân tích quy tắc của web."])
    if manifests["encoding"]:
        encoded = manifests["encoding"]
        lines.extend(["", f"Mã hóa được {encoded['english_main_images']:,} ảnh chính của danh mục tiếng Anh và "
                      f"{encoded['vietnamese_main_images']:,} ảnh chính của danh mục tiếng Việt. "
                      f"Có {encoded['photo_queries']['vi:validation']} câu validation và "
                      f"{encoded['photo_queries']['vi:test']} câu test có vector ảnh phụ."])
    if manifests["equivalence"]:
        equivalent = manifests["equivalence"]
        verdict = "trùng hoàn toàn" if equivalent["passed"] else "còn sai khác"
        lines.extend(["", f"Đối chiếu top 10 và thứ tự BM25 trên {equivalent['n_queries']} câu, "
                      f"qua {equivalent['n_comparisons']} lượt so sánh, cho kết quả {verdict}."])
    lines.extend(["", "## Validation", ""])
    tuning = manifests["tuning"]
    if tuning:
        lines.extend(["| Bước | Số cấu hình | Hệ số chọn | NDCG@10 | Recall@10 | MRR | Tỷ lệ thỏa |",
                      "|---|---:|---|---:|---:|---:|---:|"])
        for key, stage in tuning["stages"].items():
            best = stage["winner"]
            settings = ", ".join(f"{label}={value}" for label, value in best["values"].items())
            metrics = " | ".join(number(best["metrics"][metric]) for metric in METRICS)
            lines.append(f"| {key} | {len(stage['points'])} | {settings} | {metrics} |")
        lines.extend(["", "Khi bằng NDCG@10 và Recall@10, ưu tiên khoảng cách Euclid nhỏ nhất tới bộ hiện tại. "
                      "Mỗi nhóm trọng số tỉ lệ giữ đại diện gần bộ hiện tại nhất trong lưới."])
    else:
        lines.append("Chưa có điểm validation hoặc bộ hệ số được chọn.")
    lines.extend(["", "## Test", ""])
    test = manifests["test"]
    if test:
        lines.extend(["| Phép so sánh | Số câu | Cấu hình | NDCG@10 | Recall@10 | MRR | Tỷ lệ thỏa |",
                      "|---|---:|---|---:|---:|---:|---:|"])
        for name, comparison in test["comparisons"].items():
            for key, label in (("chosen", "Bộ chọn"), ("current", "Hiện tại")):
                metrics = " | ".join(number(comparison[key][metric]) for metric in METRICS)
                lines.append(f"| {TEST_LABELS[name]} | {comparison['n']} | {label} | {metrics} |")
        lines.append("")
        for name, comparison in test["comparisons"].items():
            stats = comparison["inference"].get(METRICS[0])
            if stats:
                low, high = stats["interval95"]
                lines.append(f"- {TEST_LABELS[name]}, chênh lệch NDCG@10 {stats['delta']:+.4f}, "
                             f"khoảng tin cậy 95% [{low:+.4f}, {high:+.4f}], p thô {stats['p_value']:.6f}.")
            else:
                lines.append(f"- {TEST_LABELS[name]}, validation xác nhận bộ hiện tại.")
        guard = test["english_guard"]["significantly_below_zero"]
        lines.extend(["", f"Kiểm tra tiếng Anh {'phát hiện' if guard else 'chưa phát hiện'} mức giảm có ý nghĩa. "
                      "Kết luận áp dụng hệ số chờ hiệu chỉnh Holm chung với hai phép so sánh của phần gợi ý. "
                      "`test.json` lưu kết quả theo từng câu."])
    else:
        lines.append("Chưa chạy phép đánh giá trên tập test.")
    lines.extend([
        "", "## Hạn chế", "",
        "- Giá giữ số theo đơn vị gốc của dữ liệu Amazon. Web xử lý ngân sách theo VND, nên các ràng buộc giá "
        "có thể sai về đơn vị và ảnh hưởng xếp hạng.",
        "- Nếu mục gốc có cả hai kiểu kết nối, trường `connectivity` giữ hai giá trị trong một chuỗi. "
        "So sánh bằng của web sẽ đánh dấu không thỏa khi người mua hỏi riêng một kiểu.",
        "- Tin đăng tiếng Việt và câu hỏi là dữ liệu tổng hợp. Ảnh người mua được mô phỏng bằng ảnh phụ của chính "
        "sản phẩm đích. Mỗi câu có một sản phẩm được gán làm đích.",
        "- Nhãn nhóm lấy từ benchmark. Ví dụ, mục `0692674543` có tiêu đề sách tô màu và mang nhãn tai nghe. "
        "Hai danh mục tiếng Việt và tiếng Anh cũng có kích thước khác nhau.",
        "- Danh mục gốc thiếu thời điểm đăng. Khi bằng điểm, web dùng ID bài để phân thứ tự. "
        "ID được gán theo thứ tự dòng trong danh mục gốc.",
        "- MRR tính đến hết danh sách đúng loại hàng. Tỷ lệ thỏa là trung bình theo câu của các phép kiểm "
        "trong top 10, gồm cả loại hàng. Câu không có yêu cầu được bỏ qua khi lấy trung bình tỷ lệ thỏa.",
        "", "Kịch bản chạy nằm trong `tools/web_coefficients/search/`. Prompt và câu trả lời thô nằm ở `raw/`.",
    ])
    write_text(OUTPUT / "summary.md", "\n".join(lines) + "\n")


def now():
    return datetime.now().astimezone().isoformat()


def update_status(stage, started_at, **details):
    status = {"stage": stage, "started_at": started_at, **details}
    write_json(OUTPUT / "run_status.json", status)
    summary(status)


def wait_translation(pid, started_at):
    from ctypes import wintypes

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
    kernel.WaitForSingleObject.restype = wintypes.DWORD
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    handle = kernel.OpenProcess(SYNCHRONIZE | PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        error = ctypes.get_last_error()
        if error == WIN_PROCESS_NOT_FOUND:
            return
        raise ctypes.WinError(error)
    try:
        while True:
            update_status("translation", started_at, translation_pid=pid)
            result = kernel.WaitForSingleObject(handle, WAIT_MILLISECONDS)
            if result == WAIT_OBJECT_0:
                return
            if result != WAIT_TIMEOUT:
                raise ctypes.WinError(ctypes.get_last_error())
    finally:
        kernel.CloseHandle(handle)


def stage_finished(stage, filename):
    entry = artifact(filename)
    if not entry:
        return False
    if stage == "translation":
        return entry.get("accepted") == {"listings": 3000, "validation_queries": 300} and all(
            (DATA / name).exists() for name in ("vietnamese_posts.jsonl", "vietnamese_queries.jsonl")
        )
    if stage == "tuning":
        return "chosen" in entry
    if stage == "equivalence":
        return entry["passed"]
    return True


def run(pid=None, translation_start=None):
    if pid:
        wait_translation(pid, translation_start or now())
    scripts = Path(__file__).parent
    started = perf_counter()
    for stage, script, options, filename in STAGES:
        if stage_finished(stage, filename):
            continue
        stage_start = now()
        update_status(stage, stage_start)
        log_path = OUTPUT / "logs" / f"{stage}.log"
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("ab") as log:
            log.write(f"\nRun {stage_start}\n".encode("utf-8"))
            log.flush()
            process = subprocess.run([sys.executable, "-B", "-u", str(scripts / script), *options], cwd=ROOT,
                                     stdout=log, stderr=subprocess.STDOUT, check=False)
        if process.returncode or not stage_finished(stage, filename):
            update_status(stage, stage_start, failure=f"Mã thoát {process.returncode}. Xem `logs/{stage}.log`.")
            return process.returncode or 1
    update_status(None, now(), complete=True, controller_seconds=perf_counter() - started)
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the search protocol in order, with resumable artifacts.")
    parser.add_argument("--wait-for-translation", type=int, metavar="PID")
    parser.add_argument("--translation-start", metavar="ISO_DATETIME")
    parser.add_argument("--summary", action="store_true")
    args = parser.parse_args()
    if args.summary:
        summary(artifact("run_status.json") or {})
    else:
        sys.exit(run(args.wait_for_translation, args.translation_start))
