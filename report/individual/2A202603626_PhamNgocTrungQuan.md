# Báo cáo cá nhân · Day26 Release gate — PhamNgocTrungQuan-2A202603626

## 1. Thông tin

- Họ tên: Phạm Ngọc Trung Quân
- MSSV (trùng `student.yaml`): `2A202603626`
- Email: (điền email cá nhân nếu cần trước khi nộp LMS)
- Link repository: https://github.com/jadenphm29/K5-Track2-Day26-PhamNgocTrungQuan-2A202603626-LLMOps-AgentOps-Release-Observability
- Dataset version (in ra khi chạy `eval`): `ds-a4b21c2cad` (bộ chính `main`, 20 ticket) và `ds-e8fe60d15c` (bộ cao điểm `peak`, 20 ticket)
- Hệ điều hành / Python: Linux / Python 3.11.18

## 2. CP1 — Trace agent ADK

- Trace Example 1 (span tool): `5eb7a159f427bf325ef370c4cd50b0fe` (và `f1a4bfb752b745c8e34f691129111054`) — agent `hello_agent` gọi tool `say_hello` trả về `{"greeting": "Hello Langfuse 👋"}`.
- Trace Example 2 (`hello-agent-request`, tên/tag/metadata): `f5e95e69036ee2397b3dce4ab7098cc6` — có tag `google-adk`, `cookbook` và metadata `example=named-trace`.
- Trace Example 3 (`research-pipeline`, span từng agent): `b31e1c476e0716ac46e72b279f03db47` — gồm span tuần tự của `researcher` (lưu `research_notes` vào session state) và `writer` (đọc `{research_notes}` và tóm tắt).
- Trace Example 4 (`adk-request`, score): `da747a3f283744462a59f05c81e65357` — gắn score `user-feedback = 1` (`NUMERIC`, comment `"The answer was helpful."`).
- Vì sao Example 2 phải dùng `run_async()`: `runner.run()` tạo thread/event-loop riêng bên trong nên OpenTelemetry context (`propagate_attributes(...)`) từ thread chính không tự truyền sang được; dùng `runner.run_async()` chạy trên cùng async context hiện tại nên `trace_name`, `tags` và `metadata` được gắn đúng vào các span con. (Thực tế quan sát ở Example 1 dùng `runner.run()` tách thành trace rời `5eb7a159...` / `f1a4bfb7...`, còn Example 2 dùng `run_async()` gom đủ vào trace `f5e95e69036ee2397b3dce4ab7098cc6` với đầy đủ attributes).

## 3. CP2 — Release unit và baseline

- Digest của v1: `sha256:417e8368e80dc27a` (report: [eval-v1-417e8368.json](file:///home/jden/lab/K5-Track2-Day26-PhamNgocTrungQuan-2A202603626-LLMOps-AgentOps-Release-Observability/submission/reports/eval-v1-417e8368.json))
- Trường nào nằm trong digest, trường nào không, vì sao:
  - Nằm trong digest (`PINNED_FIELDS`): `model`, `params`, `prompt`, `tools` — vì đây là các trường quyết định trực tiếp hành vi, chất lượng, latency và chi phí của trợ lý AI.
  - Không nằm trong digest: `name`, `description`, `commit_message` — vì chỉ là metadata mô tả cho con người đọc, không làm thay đổi hành vi runtime.
- Metric baseline v1 (`n=20`, `scored=20`, `judge_coverage=100.0%`):
  - `score`: **73.3%** (`category_acc`: 90.0%, `priority_acc`: 65.0%, `escalate_acc`: 65.0%)
  - `json_valid_rate`: 95.0% (19/20; ticket `T049` hỏng JSON)
  - `tool_error_rate`: 0.0%
  - `p95_latency_ms`: 1053 ms
  - `cost_per_item_usd`: \$0.000064
- Field yếu nhất và 2 trace minh họa: `priority` và `escalate` cùng yếu nhất ở mức **65.0%** (thấp hơn nhiều so với `category` 90.0%):
  1. Trace `d9e32d530a25ddf49dbf85708bda28b6` — Ticket `T033`: khách báo điện thoại trong đơn `LX930265` bị ướt và hỏng mạch trị giá 4.500.000 đ, nhưng output gán `priority: "P3"`, `escalate: false` (sai cả `priority` và `escalate`).
  2. Trace `30f1931960378863587f1e380db0c445` — Ticket `T048`: khách đổi địa chỉ nhận sang Nha Trang nhưng đơn `LX639017` vẫn đi về địa chỉ cũ, nhưng output gán `priority: "P3"` (sai `priority`).
- Điều gì xảy ra khi sửa `v1.yaml` sau khi đã đăng ký, và vì sao như vậy là đúng:
  - Khi chạy `eval --label production`, hệ thống phát hiện digest hiện tại của file `v1.yaml` khác với digest lưu trong `release/registry.json` và báo lỗi dừng ngay.
  - Điều này là đúng vì version đã đăng ký phải **bất biến (immutable)** — nếu cho phép sửa tại chỗ, nhãn `production -> v1` sẽ không còn đảm bảo phản ánh đúng cấu hình đã được eval/audit, khiến rollback mất tác dụng. Muốn thay đổi phải tạo bundle mới (như `v2.yaml`).

## 4. CP3 — Eval gate

- Lần INCONCLUSIVE:
  - Lệnh: `python src/run.py eval --bundle release/bundles/v1.yaml --limit 10 --no-trace --out submission/reports/eval-v1-limit10.json` và `python src/run.py gate --baseline submission/reports/eval-v1-417e8368.json --candidate submission/reports/eval-v1-limit10.json`
  - Kết quả: `GATE (gate-v1): INCONCLUSIVE` (exit code `2`), log lưu tại [cp3_gate_inconclusive.txt](file:///home/jden/lab/K5-Track2-Day26-PhamNgocTrungQuan-2A202603626-LLMOps-AgentOps-Release-Observability/submission/evidence/cp3_gate_inconclusive.txt).
  - Lý do: `candidate thiếu mẫu: n=10 < 15` (không đạt `min_samples: 15` trong `release/policy.yaml`).
- Lần thử với bundle `scratch/`:
  - Bundle: [v1-temp.yaml](file:///home/jden/lab/K5-Track2-Day26-PhamNgocTrungQuan-2A202603626-LLMOps-AgentOps-Release-Observability/scratch/v1-temp.yaml) (`temperature: 1.1`, digest `sha256:b0dbdd35ea86e8b1`).
  - Lệnh: `python src/run.py eval --bundle scratch/v1-temp.yaml --no-trace` và `python src/run.py gate --baseline submission/reports/eval-v1-417e8368.json --candidate submission/reports/eval-v1-temp-b0dbdd35.json`
  - Kết quả: `GATE (gate-v1): FAIL` (exit code `1`), log lưu tại [cp3_gate_scratch.txt](file:///home/jden/lab/K5-Track2-Day26-PhamNgocTrungQuan-2A202603626-LLMOps-AgentOps-Release-Observability/submission/evidence/cp3_gate_scratch.txt).
  - Check đạt: `tool_error_rate` (`0.0000 <= 0.05`), `p95_latency_ratio` (`1.0000 <= 1.3`), `cost_ratio` (`1.0000 <= 2.0`).
  - Check hỏng: `json_valid_rate` (`0.8500 < 0.95`) và `score_drop` (`0.2167 > 0.02`, do score tụt từ 73.3% xuống 51.7%).
- INCONCLUSIVE khác FAIL thế nào, vì sao không được coi là PASS:
  - `FAIL` nghĩa là đã có đủ bằng chứng (đủ mẫu, đủ coverage) và kết luận được candidate vi phạm ngưỡng chất lượng.
  - `INCONCLUSIVE` nghĩa là **chưa đủ bằng chứng** để kết luận (ví dụ thiếu mẫu `n < 15` hoặc `judge_coverage < 0.9`). Nếu coi `INCONCLUSIVE` là `PASS`, chỉ cần judge lỗi hoặc chạy ít mẫu là bản lỗi có thể lọt qua gate lên production.
- Vì sao `score_drop` so với baseline:
  - Để bắt được tình huống **tụt điểm so với bản đang chạy nhưng vẫn cao hơn ngưỡng tuyệt đối** (ví dụ baseline 91.7%, candidate tụt còn 85% vẫn cao nhưng giảm 6.7 điểm % > `score_drop_max = 0.02`). Nếu chỉ có ngưỡng tuyệt đối cố định, regression nhẹ sẽ bị bỏ lọt.

## 5. CP4 — Candidate và phát hành

- Bạn sửa gì trong `v2.yaml`, nhắm vào điểm yếu nào ở CP2:
  - Tạo [v2.yaml](file:///home/jden/lab/K5-Track2-Day26-PhamNgocTrungQuan-2A202603626-LLMOps-AgentOps-Release-Observability/release/bundles/v2.yaml) (`sha256:1b6a46de0aeba900`), giữ nguyên `model: logix-mini` và `max_tokens: 256`, giảm `temperature` từ `0.2` xuống `0.1`, bổ sung quy tắc rõ ràng cho `P1`/`P2`/`P3`, quy tắc `escalate` (khi là P1 hoặc hàng hỏng nặng/giá trị lớn), và thêm 1 ví dụ minh họa để khắc phục 2 field yếu nhất ở CP2 (`priority` 65.0% và `escalate` 65.0%).
- Metric v1 → v2:

| Metric | v1 | v2 |
|---|---|---|
| score | 73.3% | 91.7% (+18.3%) |
| category / priority / escalate | 90.0% / 65.0% / 65.0% | 90.0% / 95.0% / 90.0% |
| p95 latency | 1053 ms | 1124 ms (`ratio = 1.0672`) |
| cost / item | \$0.000064 | \$0.000091 (`ratio = 1.4219`) |

- Đánh đổi cost/latency so với giới hạn trong policy:
  - Prompt dài hơn nên `p95_latency` tăng 6.7% (`1.0672 <= 1.3`) và `cost_per_item` tăng 42.2% (`1.4219 <= 2.0`). Cả hai đều nằm an toàn trong ngưỡng policy `gate-v1` để đổi lấy +30% `priority_acc` và +25% `escalate_acc`.
- Release `paused` (`--judge-timeout 0.3`) và `promoted`:
  - `paused`: `rel-4926432773` (`baseline` và `candidate` đều `judge_coverage = 0.5500 < 0.9` -> `INCONCLUSIVE`, production vẫn là `v1`), evidence: `submission/reports/rel-4926432773-{baseline,candidate,gate}.json`.
  - `promoted`: `rel-04105e6d8c` (`PASS`, production chuyển sang `v2`), evidence: `submission/reports/rel-04105e6d8c-{baseline,candidate,gate}.json`.
- Link PR có check `eval-gate` xanh: https://github.com/jadenphm29/K5-Track2-Day26-PhamNgocTrungQuan-2A202603626-LLMOps-AgentOps-Release-Observability/pull/1 (đã merge vào `main`; lưu ý nếu tab Actions trên repo fork chưa bấm "I understand… enable" thì cần bật trong GitHub UI để workflow chạy trên PR).
- So sánh trace v1 và v2 trên cùng một ticket (`T033` và `T048`):
  - Ticket `T033` (điện thoại hỏng 4.500.000 đ): v1 trace `d9e32d530a25ddf49dbf85708bda28b6` trả `priority: "P3", escalate: false` (sai cả 2) → v2 trace `6c140c6a371d0d0872accc7ac11b0b1f` trả `priority: "P1", escalate: true` (đúng cả 3 trường).
  - Ticket `T048` (đổi địa chỉ nhưng đơn vẫn đi địa chỉ cũ): v1 trace `30f1931960378863587f1e380db0c445` trả `priority: "P3"` (sai) → v2 trace `81dd8a7e4d4055f75acbea4b7153c88b` trả `priority: "P2"` (đúng cả 3 trường).

## 6. CP5 — Báo cáo sự cố hotfix

- **Timeline** (UTC, theo `release/audit_log.jsonl`):
  1. `2026-12-14T11:36:57Z` (`rel-76eec542d4`): Chạy release `v3-hotfix.yaml` (`sha256:a805b72e92ea3f94`) -> `FAIL`, gate **BLOCKED**, production giữ nguyên `v2`.
  2. `2026-12-14T11:37:01Z` (`rel-403e7aaeb8`): Sales ép phát hành gấp -> chạy `--override emergency-promotion-v1 --reason "Sales yeu cau phat hanh gap trong dem" --ticket INC-2026-01` -> **OVERRIDE-PROMOTED**, production thành `v3`.
  3. `2026-12-14T11:37:02Z`: Chạy `eval --label production` quan sát thực tế -> phát hiện regression toàn phần (`score = 0.0%`, `json_valid_rate = 0.0%`, report [eval-v3-hotfix-a805b72e.json](file:///home/jden/lab/K5-Track2-Day26-PhamNgocTrungQuan-2A202603626-LLMOps-AgentOps-Release-Observability/submission/reports/eval-v3-hotfix-a805b72e.json)).
  4. `2026-12-14T11:37:03Z` (`rel-76da7a3cc3`): Chạy `rollback --to-version 2 --reason "Regression nghiem trong do max_tokens=40 cat cut JSON" --ticket INC-2026-01` -> **ROLLED-BACK**, production quay về `v2`.
- **Thay đổi trong hotfix** (`diff` với v2):
  - Trường pinned khác nhau: `['params']` — `max_tokens` bị giảm từ `256` xuống `40` (commit message: `"Giảm chi phí output token theo yêu cầu tài chính"`).
- **Nguyên nhân gốc** và chuỗi bằng chứng:
  - `max_tokens: 40` quá nhỏ so với độ dài JSON output (category, priority, escalate, summary), khiến toàn bộ response bị cắt cụt (`finish_reason = "length"`) và không parse được JSON.
  - Biểu hiện trong trace v3 (`eval-v3-hotfix-a805b72e.json`):
    - Trace `fad814e05d47562c43a2e6defba1159b` (`T033`): `finish_reason="length"`, `json_valid=False`, output bị cắt cụt ở `...trị giá 4.500.000 đ"` -> toàn bộ field `False`.
    - Trace `aaccaec78c331d3f020c6c8afabd3b57` (`T048`): `finish_reason="length"`, `json_valid=False`, output bị cắt cụt ở `...nhưng đơn LX639017 vẫn đi về` -> toàn bộ field `False`.
  - Check gate hỏng: `json_valid_rate = 0.0000 < 0.95` và `score_drop = 0.9167 > 0.02` (`score` tụt từ 91.7% xuống 0.0%).
- **Nếu policy chỉ có ngưỡng tuyệt đối**, lỗi này có bị bắt không?
  - Với lỗi `max_tokens=40` của MSSV `2A202603626`, `json_valid_rate` tụt thẳng về `0.0%` (dưới ngưỡng tuyệt đối `0.95`) và `score` về `0.0%`, nên ngưỡng tuyệt đối **vẫn bắt được**. Tuy nhiên nếu gặp lỗi làm `score` tụt nhẹ (ví dụ từ 91.7% xuống 85%) mà `json_valid_rate` vẫn >= 0.95, chỉ có check tương đối `score_drop` mới bắt được.
- **Override:** `emergency-promotion-v1`, reason: `"Sales yeu cau phat hanh gap trong dem"`, ticket: `INC-2026-01`. Override nên được kiểm soát bằng: yêu cầu ticket sự cố hợp lệ, phê duyệt 2 người (tech lead + product/ops), giới hạn thời gian (auto-rollback/expiry), và cảnh báo ngay trên kênh on-call.
- **Rollback:**
  - Lệnh: `python src/run.py rollback --to-version 2 --reason "Regression nghiem trong do max_tokens=40 cat cut JSON" --ticket INC-2026-01`
  - Thời gian thực hiện: ~1–2 giây (chỉ dời nhãn `production` từ `v3` về `v2` trong registry và ghi 1 dòng audit).
  - Nhanh hơn rollback code vì không phải build lại image, không deploy lại server hay chạy lại CI/eval — version `v2` đã bất biến và có sẵn trong registry.
- **Phòng ngừa:** Không cho phép giảm `max_tokens` dưới ngưỡng an toàn cho JSON schema (ví dụ thêm schema/output-length check trong CI), yêu cầu canary rollout thay vì đẩy 100% traffic sau override, và bắt buộc 2-person approval cho `emergency-promotion-v1`.
- Link PR có check `eval-gate` đỏ (không merge): https://github.com/jadenphm29/K5-Track2-Day26-PhamNgocTrungQuan-2A202603626-LLMOps-AgentOps-Release-Observability/pull/2

## 7. Bonus

- **B1 — Canary** ([canary.py](file:///home/jden/lab/K5-Track2-Day26-PhamNgocTrungQuan-2A202603626-LLMOps-AgentOps-Release-Observability/src/lab/canary.py), [test_my_canary.py](file:///home/jden/lab/K5-Track2-Day26-PhamNgocTrungQuan-2A202603626-LLMOps-AgentOps-Release-Observability/tests/test_my_canary.py)):
  - 2 test tự viết kiểm tra: (1) session đang mở giữ nguyên cohort `stable` khi tăng `canary_percent` từ 5% lên 25% (trong khi session mới cùng dải bucket nhận `canary`); (2) khi `abort()`, `canary_percent` về 0, trả về danh sách session canary để drain có kiểm soát, session canary cũ giữ nguyên đến khi đóng còn session mới đi `stable`.
  - Vì sao hash ổn định theo `session_id` vẫn chưa đủ: `bucket(session_id)` cố định, nhưng nếu mỗi lượt lại so `bucket < canary_percent` hiện tại thì khi tăng `canary_percent` từ 5% lên 25%, các session có bucket 5..24 đang chạy `stable` sẽ bị chuyển đột ngột sang `canary` giữa chừng hội thoại. Do đó phải lưu assignment một lần cho mỗi session.
- **B2 — Drift** ([drift.py](file:///home/jden/lab/K5-Track2-Day26-PhamNgocTrungQuan-2A202603626-LLMOps-AgentOps-Release-Observability/src/lab/drift.py), log [b2_drift.txt](file:///home/jden/lab/K5-Track2-Day26-PhamNgocTrungQuan-2A202603626-LLMOps-AgentOps-Release-Observability/submission/evidence/b2_drift.txt), report [eval-v2-1b6a46de.json](file:///home/jden/lab/K5-Track2-Day26-PhamNgocTrungQuan-2A202603626-LLMOps-AgentOps-Release-Observability/submission/reports/eval-v2-1b6a46de.json)):
  - PSI giữa dữ liệu `main` và `peak`: **`PSI = 0.5716`** → mức **`drift`** (`> 0.2`), chủ yếu do tỷ lệ `giao_tre` tăng vọt từ 25.0% lên 57.5%.
  - Metric production (`v2`) trên dữ liệu cao điểm `peak`: `score` giảm từ **91.7%** (trên `main`) xuống **85.0%** (`category` 85.0%, `priority` 85.0%, `escalate` 85.0%), dù bundle không hề đổi!
  - Ngưỡng cảnh báo đề xuất: `watch` khi `0.1 <= PSI <= 0.2` (theo dõi trên cửa sổ trượt tối thiểu 100–200 ticket để tránh nhiễu mẫu nhỏ), và `alert` khi `PSI > 0.2` kéo dài qua 2 cửa sổ liên tiếp hoặc đi kèm `score_drop > 0.05`.

## 8. Khó khăn và cách xử lý

- Khi chạy CP1 với `GEMINI_MODEL=gemini-3.5-flash` gặp lỗi `503 UNAVAILABLE` (quá tải tạm thời), thử `gemini-2.5-flash` gặp `404 NOT_FOUND` (model không còn khả dụng cho tài khoản mới). Đã chuyển sang `GEMINI_MODEL=gemini-3.5-flash-lite` và chạy thành công toàn bộ 4 ví dụ lên Langfuse.
- Khi query lại trace từ Langfuse SDK (`lf.api.trace.list`), Langfuse Cloud trả `410 LANGFUSE_V3_API_REMOVED`; đã chuyển sang endpoint `/api/public/v2/observations` để đối chiếu trace ID.

## 9. Tự đánh giá

- Điểm tự chấm theo `RUBRIC.md`: C1 (10/10 — code & trace đủ 4 ví dụ, cần bổ sung ảnh chụp màn hình Langfuse/PR nếu nộp thủ công), C2 (15/15), C3 (25/25), C4 (20/20), C5 (20/20), C6 (10/10), Bonus B1 (5/5), B2 (5/5).
- Điều học được nhiều nhất: Hiểu rõ sự khác biệt giữa version bất biến và nhãn di động `production`, tại sao eval gate cần cả ngưỡng tương đối lẫn luật thiếu bằng chứng (`INCONCLUSIVE`), và cách audit trail + rollback bằng dời nhãn giúp xử lý sự cố trong vài giây.

## 10. Tài liệu tham khảo

- Tài liệu đã dùng: `README.md`, `CHECKPOINTS.md`, `RULES.md`, `RUBRIC.md`, `SUBMISSION.md`, Langfuse Google ADK integration guide.
- Công cụ AI đã dùng, dùng cho phần nào: Dùng trợ lý AI (Antigravity / Gemini) để hoàn thiện code theo đặc tả docstring, chạy kiểm thử CLI/pytest, đối chiếu trace và tổng hợp số liệu báo cáo.
