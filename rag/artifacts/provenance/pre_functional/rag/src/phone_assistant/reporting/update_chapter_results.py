"""Render only recorded result artifacts into the editable chapter draft; missing evidence stays pending."""
import json
import re

from phone_assistant.recommendation.recsys_data import ROOT, sha256
from phone_assistant.common.project_layout import relative_path

CHAPTER = ROOT / "docs/CHUONG_1_2.md"


def recorded(relative):
    path = ROOT / relative_path(relative)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def extension_blocks(provenance):
    blocks = {}
    path = ROOT / 'artifacts/evaluation/results_rag_generation_analysis_v1/analysis.json'
    if path.exists():
        report = json.loads(path.read_text(encoding="utf-8")); overall = report["overall"]
        lines = [f"Pilot thiết kế {overall['planned']} output trên ba nhóm context; sinh được **{overall['generated']}**, judge hợp lệ **{overall['judged']}**, bắt đầu {report['requests_started']} API request (ngoài một probe). Dừng ngay khi quota ngày lỗi 429; mẫu thiếu/lỗi vẫn ở mẫu số coverage.", "",
            "| Arm | Dự kiến | Sinh được | Judge hợp lệ | F macro/câu | F micro/claim |", "|---|---:|---:|---:|---:|---:|"]
        for arm, row in report["by_arm"].items():
            lines.append(f"| {arm} | {row['planned']} | {row['generated']} | {row['judged']} | {row['answer_macro_faithfulness']:.6f} | {row['claim_micro']['faithfulness']:.6f} |")
        claims = overall["claim_micro"]
        unsupported = {arm: row["claim_micro"]["context_unsupported_rate"] for arm, row in report["by_arm"].items()}
        lines += ["", f"Trên output được chấm: {claims['supported']} supported / {claims['unsupported']} unsupported / {claims['unknown']} unknown theo judge. Mỗi câu tính supported/(supported + unsupported); F macro là trung bình theo câu, F micro gộp claim nên các câu dài có trọng số lớn hơn. Unknown giữ riêng, không tự coi là đúng. Relevance theo rubric 0–2 do cùng provider chấm đạt trung bình {overall['answer_macro_relevance_0_to_2']:.2f}. Đây không phải nhãn người, độ đúng ngoài đời hoặc kết quả Ragas.", "",
            f"Có {len(report['complete_judged_pairs'])} cặp chấm đủ thuộc hai nhóm context. Các claim bị gắn unsupported có cả phát biểu thiếu ảnh/bằng chứng; cần người kiểm lại, không mặc nhận là hallucination thật. Text-only và text+image chưa được so như hai mẫu người dùng độc lập. Mẫu người chấm vẫn được giữ riêng.", "",
            "![Hình 2.2. Coverage của pilot sinh RAG; output thiếu/lỗi vẫn được báo.](research_figures/extensions/generation_coverage.png)", "",
            "Nguồn: `evaluation/results_rag_generation_analysis_v1/analysis.json`; câu gốc, context, ảnh và request journal ở `results_rag_generation_pilot_v1`. Không gọi thêm API để thay câu trả lời điểm thấp."]
        lines += ["", f"Proxy hallucination theo context (tỷ lệ claim bị judge gắn unsupported trong số claim đã quyết định) là {unsupported['text_only']:.6f} ở text-only và {unsupported['text_image']:.6f} ở text+image. Vì các flag về thiếu bằng chứng có thể là lỗi judge, không diễn giải đây là tỷ lệ bịa thông tin đã được người xác nhận."]
        blocks["RESULTS_GENERATION"] = "\n".join(lines)
        provenance[str(path.relative_to(ROOT))] = sha256(path)
    else:
        blocks["RESULTS_GENERATION"] = "**Chưa có pilot generation hoàn tất được đối chiếu artefact.**"
    path = ROOT / 'artifacts/evaluation/results_electronics_anchored_analysis_v1/analysis.json'
    if path.exists():
        report = json.loads(path.read_text(encoding="utf-8")); baseline = report["frozen_text_baseline"]
        lines = [f"Follow-up giữ nền ngữ nghĩa: **18 checkpoint được kiểm chứng**, chọn alpha chung **{report['selected_alpha']}** bằng validation rồi mới chấm chín run thuộc alpha đó. Test này đã được xem trong phát triển đợt trước.", "",
            "| Arm | Rec HR@10 | Rec NDCG@10 | Query HR@10 | Query NDCG@10 |", "|---|---:|---:|---:|---:|",
            f"| Frozen text | — | — | {baseline['hr@10']:.6f} | {baseline['ndcg@10']:.6f} |"]
        for arm, row in report["summary"].items():
            values = [row[task][metric]["mean"] for task in ("test", "query_test") for metric in ("hr@10", "ndcg@10")]
            lines.append(f"| {arm} | " + " | ".join(f"{v:.6f}" for v in values) + " |")
        lines += ["", "![Hình 2.3. Query retrieval sau khi chọn alpha bằng validation; đường gạch là frozen text.](research_figures/extensions/anchored_query_retrieval.png)", "",
            "| Query comparison | Metric | Mean delta | Paired-user 95% interval |", "|---|---|---:|---|"]
        for comparison in ("residual_joint_minus_frozen_text", "residual_bidirectional_minus_frozen_text"):
            for metric, value in report["paired_bootstrap"][comparison].items():
                low, high = value["percentile_ci95"]
                lines.append(f"| {comparison} | {metric} | {value['mean_delta']:+.6f} | [{low:+.6f}; {high:+.6f}] |")
        lines += ["", "Khoảng theo 38 user query, có điều kiện trên ba seed, không hiệu chỉnh nhiều phép so. Cần so cả frozen text và detached control; tăng so query head ngẫu nhiên cũ chưa chứng minh joint đem lại lợi ích. Không bật mặc định phục vụ dựa trên test này. Nguồn: `evaluation/results_electronics_anchored_analysis_v1/analysis.json`."]
        blocks["RESULTS_ANCHORED"] = "\n".join(lines)
        provenance[str(path.relative_to(ROOT))] = sha256(path)
    else:
        blocks["RESULTS_ANCHORED"] = "**Grid giữ nền ngữ nghĩa đang chạy train/validation; chưa có test score của suite này trước khi chọn alpha.**"
    path = ROOT / 'artifacts/evaluation/results_electronics_robustness_analysis_v1/analysis.json'
    if path.exists():
        report = json.loads(path.read_text(encoding="utf-8"))
        lines = ["Mở rộng ba mức giữ train mục tiêu 25/50/75%, hai mask, ba seed/model: **36 run** trong bảng, gồm sáu run sparse50 cũ được tái sử dụng. Mọi cell giữ nguyên heldout/catalog, chọn checkpoint bằng validation. Tỷ lệ thực tế cao hơn tỷ lệ mục tiêu do làm tròn lên theo user.", "",
            "| Giữ mục tiêu | Mask | Giữ thực tế | MM HR@10 | GCL HR@10 | MM NDCG@10 | GCL NDCG@10 |", "|---|---|---:|---:|---:|---:|---:|"]
        for row in report["cells"]:
            mm, gcl = row["methods"]["graph_multimodal"], row["methods"]["graph_multimodal_gcl"]
            lines.append(f"| {row['fraction']:.0%} | {row['mask_seed']} | {row['actual_retain_fraction']:.2%} | {mm['hr@10']:.6f} | {gcl['hr@10']:.6f} | {mm['ndcg@10']:.6f} | {gcl['ndcg@10']:.6f} |")
        lines += ["", "![Hình 2.4. Độ nhạy với lượng tương tác train; chấm nhỏ biểu diễn mean từng mask.](research_figures/extensions/feedback_robustness.png)", "",
            "| Giữ mục tiêu | Metric | GCL minus MM | Paired-user 95% interval |", "|---|---|---:|---|"]
        for fraction, row in report["aggregated"].items():
            for metric, value in row["GCL_minus_MM"].items():
                low, high = value["percentile_ci95"]
                lines.append(f"| {float(fraction):.0%} | {metric} | {value['mean_delta']:+.6f} | [{low:+.6f}; {high:+.6f}] |")
        lines += ["", "Trung bình qua ba model seed và hai mask trước khi bootstrap user. Khoảng không bao phủ toàn bộ bất định từ mask/train data; các mức dùng chung heldout nên không phải quần thể test độc lập. Báo mọi cell, không lấy mask tốt nhất làm đại diện. Phép thử mất phản hồi chưa chứng minh khử nhiễu xã hội thật. Nguồn: `evaluation/results_electronics_robustness_analysis_v1/analysis.json`."]
        blocks["RESULTS_ROBUSTNESS"] = "\n".join(lines)
        provenance[str(path.relative_to(ROOT))] = sha256(path)
    else:
        blocks["RESULTS_ROBUSTNESS"] = "**Mở rộng ba mức giữ train và hai mask đang chạy; chưa kết luận từ grid thiếu cell.**"
    path = ROOT / 'artifacts/evaluation/results_electronics_history_guidance_v1/analysis.json'
    if path.exists():
        report = json.loads(path.read_text(encoding="utf-8")); beta = report["selected_beta"]
        lines = [f"Đối chứng profile nội dung chọn beta chung **{beta}** bằng validation, sau khi alpha anchored đã khóa. Không train lại encoder/graph. Frozen text có một run xác định, mỗi anchored arm trung bình ba seed.", "",
            "| Ranker | HR beta=0 | HR beta chọn | NDCG beta=0 | NDCG beta chọn |", "|---|---:|---:|---:|---:|"]
        for method, row in report["arms"].items():
            before, after = row["0.0"]["mean"], row[str(beta)]["mean"]
            lines.append(f"| {method} | {before['hr@10']:.6f} | {after['hr@10']:.6f} | {before['ndcg@10']:.6f} | {after['ndcg@10']:.6f} |")
        if beta == 0:
            lines += ["", "Validation chọn beta=0, nên thiết lập được chọn giữ nguyên điểm không cộng prior. Đối chứng này chưa ủng hộ cộng mean-history prior đồng loạt cho mọi query; không suy ra mọi cách cá nhân hóa đều vô ích."]
        lines += ["", "Profile chỉ từ item train của đúng user; validation/test không được bổ sung vào history. Các câu cùng user được macro-average; interval và mọi output ở artefact. Đây là proxy lịch sử review trong nghiên cứu, chưa là log người truy cập web, và chưa phải lợi ích joint training. Test đã được xem trong phát triển; không tuning beta theo test. Nguồn: `evaluation/results_electronics_history_guidance_v1/analysis.json`."]
        blocks["RESULTS_HISTORY"] = "\n".join(lines)
        provenance[str(path.relative_to(ROOT))] = sha256(path)
    else:
        blocks["RESULTS_HISTORY"] = "**Đối chứng lịch sử train đã khai báo; chờ grid anchored hoàn tất và alpha được khóa bằng validation.**"
    latency_paths = [ROOT / 'artifacts/evaluation/results_electronics_latency_v1' / f"{phase}.json" for phase in ("search", "text", "clip", "anchored")]
    if all(path.exists() for path in latency_paths):
        lines = ["Microbenchmark Electronics với 12 query validation được chọn theo ID cố định, CPU hai threads, từng pha một sau khi train dừng. Search/anchored có bốn vòng đo sau một vòng warmup; encode có một query warmup và 12 query đo.", "",
            "| Pha | Số mẫu | Trung vị ms | p95 ms |", "|---|---:|---:|---:|"]
        for path in latency_paths:
            report = json.loads(path.read_text(encoding="utf-8")); row = report["timing"]
            lines.append(f"| {report['phase']} | {row['samples']} | {row['p50_ms']:.3f} | {row['p95_ms']:.3f} |")
            provenance[str(path.relative_to(ROOT))] = sha256(path)
        lines += ["", "Search dùng query vectors cached; text/clip đo encode thật và tách model load. Anchored dùng item vectors đã export, chưa tính graph refresh, guard, web transport hoặc generation. Không cộng các p95 thành latency tổng; không dùng làm số đo tải đồng thời/SLA. Nguồn: `evaluation/results_electronics_latency_v1`."]
        blocks["RESULTS_LATENCY"] = "\n".join(lines)
    else:
        blocks["RESULTS_LATENCY"] = "**Microbenchmark Electronics theo pha sẽ chạy sau khi các job train dừng; chưa điền số đo giả.**"
    return blocks


def main():
    blocks, provenance = {}, {}
    path = ROOT / 'data/external/benchmarks/connected_electronics_v2/summary.json'
    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
        blocks["DATASET_TABLE"] = (f"Tập mới `connected_electronics_v2`: **{data['items']:,} item, {data['users']:,} user**, "
            f"train/validation/test = **{data['split_events']['train']:,}/{data['split_events']['validation']:,}/{data['split_events']['test']:,}**. "
            f"Gồm {data['base_users']} user nguồn hội thoại và {data['support_users']} user bổ sung từ archive chính thức. "
            f"Train2-core: {data['train_two_core']}. Catalog được chọn từ nguồn phụ, không đại diện toàn Electronics. "
            "Nguồn: `external_datasets/benchmarks/connected_electronics_v2/summary.json`.")
        provenance[str(path.relative_to(ROOT))] = sha256(path)
    else:
        blocks["DATASET_TABLE"] = "**Đang chuẩn bị split Electronics mới; chưa có thống kê hoàn tất để báo cáo.**"
    path = ROOT / 'artifacts/evaluation/results_electronics_multimodal_v1/experiment.json'
    if path.exists():
        report = json.loads(path.read_text(encoding="utf-8"))
        pop = report["popularity"]["test"]["all"]
        lines = ["| Mô hình Electronics | HR@10 mean | NDCG@10 mean |", "|---|---:|---:|",
            f"| Pop | {pop['hr@10']:.6f} | {pop['ndcg@10']:.6f} |"]
        for method, row in report["summary"].items():
            values = row["test"]["all"]
            lines.append(f"| {method} | {values['hr@10']['mean']:.6f} | {values['ndcg@10']['mean']:.6f} |")
        lines += ["", "Nguồn: `evaluation/results_electronics_multimodal_v1/experiment.json`; 3 seed, chọn checkpoint bằng validation. Đây là kết quả thí nghiệm mới; không tự suy ra cải thiện đáng kể nếu chưa phân tích uncertainty."]
        blocks["RESULTS_RECSYS"] = "\n".join(lines)
        provenance[str(path.relative_to(ROOT))] = sha256(path)
    else:
        blocks["RESULTS_RECSYS"] = "**Thí nghiệm RecSys Electronics đang thực hiện; chưa có bảng kết quả hoàn tất.**"
    for key, folder, field in (("RESULTS_IR", "results_electronics_ir_v1", "metrics"),
                               ("RESULTS_VOGUE", "results_vogue_ir_v1", "metrics")):
        path = ROOT / 'artifacts/evaluation' / folder / "experiment.json"
        if not path.exists():
            blocks[key] = "**Chưa có kết quả hoàn tất của phép đánh giá này.**"; continue
        report = json.loads(path.read_text(encoding="utf-8"))
        values = report[field]["test"] if key == "RESULTS_IR" else report[field]
        lines = ["| Phương án | Recall@10 | NDCG@10 | MRR@10 | Coverage@10 |", "|---|---:|---:|---:|---:|"]
        for method, row in values.items():
            lines.append(f"| {method} | {row['recall@10']:.6f} | {row['ndcg@10']:.6f} | {row['mrr@10']:.6f} | {row['coverage@10']:.6f} |")
        lines += ["", f"Nguồn: `evaluation/{folder}/experiment.json`. " + ("Electronics: first query mô phỏng, qrels một target, macro theo user." if key == "RESULTS_IR" else
            "VOGUE: pilot không train trên 60 hội thoại người–người, chỉ dùng lượt seeker đầu, gold lựa chọn cuối; không gọi là held-out user study hoặc đánh giá hội thoại tương tác.")]
        blocks[key] = "\n".join(lines)
        provenance[str(path.relative_to(ROOT))] = sha256(path)
    coupling_lines = []
    path = ROOT / 'artifacts/evaluation/results_electronics_coupling_v1/experiment.json'
    if path.exists():
        report = json.loads(path.read_text(encoding="utf-8"))
        coupling_lines = ["| Inference arm | Retrieval R@10 | Retrieval NDCG@10 | Feed HR@10 | Abstention |", "|---|---:|---:|---:|---:|"]
        for name, row in report["summary"]["test"].items():
            coupling_lines.append(f"| {name} | {row['retrieval']['recall@10']:.6f} | {row['retrieval']['ndcg@10']:.6f} | {row['feed']['recall@10']:.6f} | {row['abstention_rate']:.6f} |")
        coupling_lines += ["", "Nguồn: `evaluation/results_electronics_coupling_v1/experiment.json`; seed 42 cố định, cùng query cache/weights, không generation. Parser mở rộng Electronics vẫn là heuristic; target unknown/violation được giữ trong artefact."]
        provenance[str(path.relative_to(ROOT))] = sha256(path)
    else:
        coupling_lines = ["**Chưa có inference ablation Electronics hoàn tất.**"]
    path = ROOT / 'artifacts/evaluation/results_electronics_joint_v1/experiment.json'
    if path.exists():
        report = json.loads(path.read_text(encoding="utf-8"))
        coupling_lines += ["", "| Joint arm | RecSys HR@10 | RecSys NDCG@10 | Query HR@10 | Query NDCG@10 |", "|---|---:|---:|---:|---:|"]
        for name, row in report["summary"].items():
            values = [row[task][metric]["mean"] for task in ("test", "query_test") for metric in ("hr@10", "ndcg@10")]
            coupling_lines.append(f"| {name} | " + " | ".join(f"{v:.6f}" for v in values) + " |")
        coupling_lines += ["", "Nguồn: `evaluation/results_electronics_joint_v1/experiment.json`; cùng 3 seed và 100 epoch giữa các joint arm, tiêu chí validation tổng hợp. Không so như cùng checkpoint selection với bảng RecSys-only; query score không thay chất lượng câu trả lời."]
        provenance[str(path.relative_to(ROOT))] = sha256(path)
    else:
        coupling_lines += ["", "**Joint training Electronics đang thực hiện; chưa đưa bảng chưa đủ run vào kết luận.**"]
    blocks["RESULTS_CO_GUIDING"] = "\n".join(coupling_lines)
    path = ROOT / 'artifacts/evaluation/results_electronics_sparse50_v1/experiment.json'
    if path.exists():
        report = json.loads(path.read_text(encoding="utf-8"))
        sparse = recorded('data/external/benchmarks/electronics_sparse50_v1/summary.json')
        lines = [f"Thử nghiệm thiếu phản hồi giữ **{sparse['train_after']:,}/{sparse['train_before']:,}** cạnh train ({sparse['actual_retain_fraction']:.2%}), làm tròn lên theo từng user và giữ ít nhất một cạnh. Validation/test, ID và metadata không đổi. Mask cố định, không dùng nhãn giữ lại để chọn mask.", "",
            "| Sparse view model | HR@10 | NDCG@10 |", "|---|---:|---:|"]
        for name, row in report["summary"].items():
            values = row["test"]["all"]
            lines.append(f"| {name} | {values['hr@10']['mean']:.6f} | {values['ndcg@10']['mean']:.6f} |")
        lines += ["", "Nguồn: `evaluation/results_electronics_sparse50_v1/experiment.json`; phân tích paired-user ở `results_electronics_sparsity_analysis_v1`. Đây là một mức missing-feedback, không phải bằng chứng giải quyết mọi độ thưa hay loại nhiễu xã hội thật."]
        blocks["RESULTS_SPARSITY"] = "\n".join(lines)
        provenance[str(path.relative_to(ROOT))] = sha256(path)
    else:
        blocks["RESULTS_SPARSITY"] = "**Đã khai báo phép thử missing-feedback trước khi xem kết quả chính; chưa có đủ run để báo bảng.**"
    blocks.update(extension_blocks(provenance))
    text = CHAPTER.read_text(encoding="utf-8")
    for name, content in blocks.items():
        start, end = f"<!-- {name} -->", f"<!-- END_{name} -->"
        if text.count(start) != 1 or text.count(end) != 1:
            raise ValueError(f"Expected one complete chapter block: {name}")
        pattern = re.escape(start) + ".*?" + re.escape(end)
        text, count = re.subn(pattern, lambda _: start + "\n\n" + content + "\n\n" + end, text, count=1, flags=re.S)
        if count != 1: raise ValueError(f"Missing chapter marker: {name}")
    for folder in ("results_electronics_analysis_v1", "results_electronics_sparsity_analysis_v1",
                   "results_electronics_joint_analysis_v1"):
        path = ROOT / 'artifacts/evaluation' / folder / "analysis.json"
        if path.exists():
            provenance[str(path.relative_to(ROOT))] = sha256(path)
    CHAPTER.write_text(text, encoding="utf-8")
    (ROOT / "docs/CHUONG_1_2_RESULT_SOURCES.json").write_text(json.dumps(provenance, indent=2), encoding="utf-8")
    print(f"Updated {len(blocks)} chapter blocks from {len(provenance)} recorded artifacts")


if __name__ == "__main__":
    main()
