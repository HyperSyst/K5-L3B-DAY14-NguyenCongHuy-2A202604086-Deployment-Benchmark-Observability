# Benchmark & Observability Report — Day 14

**Họ tên** Nguyễn Công Huy

**Ngày chạy** 26/11/2026

**Môi trường** Windows, Python 3.11, Intel Core i7-12650H (10 nhân, 16 luồng), 15,7 GiB RAM. Agent và client benchmark chạy cùng máy qua loopback. v1 dùng cổng `8001`, v2 dùng cổng `8002`.

---

## 1. SLO của agent

| SLI | SLO | Lý do chọn ngưỡng này |
|---|---|---|
| p95 latency `/ask` | ≤ 500 ms | Ngưỡng mặc định của load test để kiểm tra khoảng chờ của phần lớn request thành công. |
| Error rate `/ask` | ≤ 2% | Ngưỡng mặc định của load test để giới hạn tỷ lệ request thất bại. |
| Accuracy trên golden dataset | 100% ở lần kiểm cuối, không có regression | Bộ test cố định có 23 câu. Bản v2 đã sửa phải đạt cả 23 câu và giữ các câu đã đạt ở baseline. |

### Đọc `/metrics` (Exercise 7.1)

```text
http_requests_total{method="POST",route="/ask",status="200"} 1.0
agent_in_flight_requests 0.0
http_request_duration_seconds_count{method="GET",route="/health"} 1.0
agent_question_length_chars_count 1.0
agent_question_length_chars_sum 40.0
agent_question_length_chars_bucket{le="50.0"} 1.0
```

`http_requests_total` là counter tích lũy. `agent_in_flight_requests` là gauge, bằng 0 khi request đã xong. `http_request_duration_seconds` và `agent_question_length_chars` là histogram. Câu hỏi Prometheus đo được dài 40 ký tự và xuất hiện trong bucket `≤50`.

Dùng route template giữ số giá trị label hữu hạn. Nếu dùng URL thô, mỗi URL lạ có thể tạo tập time series mới cho counter và nhiều bucket histogram, làm tăng RAM và chi phí truy vấn Prometheus. Middleware gom các URL chưa khớp vào `unmatched`. Histogram độ dài cũng dùng bucket cố định để tránh tạo series cho từng độ dài.

---

## 2. Benchmark hiệu năng (develop, `load_test.py`)

Mỗi lượt đo gửi 300 request với `mock-llm-small` và `MOCK_ERROR_RATE=0.01` trên agent v2 trước khi sửa knowledge base. Latency trong báo cáo chỉ tính các request HTTP 200, còn error rate tính trên toàn bộ request. Warm-up nằm ngoài số đo. [Report JSON](06-lab-complete/benchmark-observability/develop/reports/)

### 2.1 Concurrency vs latency (agent v2)

| Concurrency | RPS | p50 (ms) | p95 (ms) | p99 (ms) | Error rate | SLO |
|---|---|---|---|---|---|---|
| 1 | 4,05 | 194,6 | 235,9 | 1694,8 | 1,33% | PASS |
| 10 | 35,61 | 188,3 | 446,3 | 1707,6 | 0,33% | PASS |
| 50 | 189,49 | 203,8 | 485,1 | 513,5 | 1,00% | PASS |
| 100 | 41,33 | 803,8 | 4968,8 | 5322,4 | 1,00% | FAIL |

RPS tăng đến mức 50 rồi giảm ở mức 100, trong khi p95 từ 485,1 ms tăng lên 4968,8 ms. Mức 100 trượt SLO latency dù error rate vẫn đạt. Chi phí lập lịch và xử lý kết nối cùng máy có thể góp phần. Mỗi mức chỉ chạy một lượt với jitter và request chậm ngẫu nhiên, nên số liệu chưa xác định được nút thắt cụ thể hay ngưỡng công suất ổn định.

### 2.2 Tail latency

| `MOCK_SLOW_RATE` | avg (ms) | p95 (ms) | p99 (ms) |
|---|---|---|---|
| 0 | 201,8 | 452,4 | 494,7 |
| 0.03 (mặc định) | 237,7 | 468,6 | 1690,7 |
| 0.1 | 377,0 | 1697,4 | 1968,5 |

Ba lượt giữ concurrency ở 20 và khởi động lại v2 cho mỗi `MOCK_SLOW_RATE`. Khi tăng từ 0 lên 0.03, avg tăng từ 201,8 lên 237,7 ms, còn p99 tăng từ 494,7 lên 1690,7 ms. Một nhóm nhỏ request chậm ảnh hưởng mạnh tới phần đuôi nhưng bị pha loãng trong trung bình. Đến 0.1, p95 cũng tăng lên 1697,4 ms và trượt SLO. Dùng p95 cho mục tiêu chính và theo dõi thêm p99 để thấy tình trạng nhóm request chậm nhất.

---

## 3. Benchmark chất lượng (develop, `eval/run_eval.py`)

Eval chạy trên 23 câu của golden dataset với `MOCK_ERROR_RATE=0` cho cả hai phiên bản để lỗi upstream ngẫu nhiên không ảnh hưởng đến phép đo chất lượng. `MOCK_SLOW_RATE` giữ ở 0.03. Token và chi phí USD là số mô phỏng do agent trả về.

| Chỉ số | Agent v1 | Agent v2 | Agent v2 (sau khi sửa KB) |
|---|---|---|---|
| Accuracy | 1/23 (4,35%) | 21/23 (91,30%) | 23/23 (100%) |
| Avg tokens / câu | 57,1 | 109,1 | 114,6 |
| Tổng cost (USD) | 0,000404 | 0,000762 | 0,000799 |
| Cost / câu đúng (USD) | 0,00040395 | 0,00003627 | 0,00003472 |
| Quality gate | FAIL (ngưỡng 80%) | PASS (ngưỡng 80%) | PASS (ngưỡng 100%, 0 regression) |

**Những câu v2 trả lời sai ban đầu và cách sửa**

| ID | Keyword bị thiếu | Bạn đã sửa gì |
|---|---|---|
| `security-02` | `token`, `hết hạn`, `chữ ký` | Thêm tài liệu về JWT, cách xác minh chữ ký và hạn dùng, cùng khác biệt với API key. |
| `scaling-03` | `cpu`, `memory`, `custom metrics` | Thêm tài liệu về chỉ số Kubernetes HPA dùng để điều chỉnh số replica. |

### Quality gate trong CI

Chạy agent v2 với `MOCK_ERROR_RATE=0`, đợi `/health` sẵn sàng rồi chạy `python eval/run_eval.py --url http://localhost:8002 --min-accuracy 0.85` trong job của pull request. Có thể thêm `--baseline` trỏ tới report của bản đã phát hành để phát hiện câu từ đạt thành rớt. Khi accuracy dưới ngưỡng hoặc có regression, script trả exit code `1`, làm job thất bại. Đặt job này làm required status check của nhánh chính để chặn merge khi gate thất bại.

### Trade-off chất lượng, chi phí và latency

v2 ban đầu dùng nhiều token và tốn tổng chi phí hơn v1 do thêm context. Chi phí trên mỗi câu đúng giảm từ 0,00040395 xuống 0,00003627 USD vì số câu đúng tăng từ 1 lên 21. Sau khi bổ sung hai tài liệu, tổng chi phí lên 0,000799 USD nhưng chi phí trên mỗi câu đúng giảm tiếp xuống 0,00003472 USD. Chỉ số này tính cả phần chi phí đã dùng cho các câu sai nên thể hiện hiệu quả tốt hơn khi so sánh hai bản.

Trong eval ban đầu, p50 của v1 là 166,5 ms và của v2 là 202,4 ms. Pipeline v2 có thêm retrieval và prompt dài hơn. Latency từ 23 câu cùng cơ chế tạo request chậm ngẫu nhiên chỉ dùng để tham khảo. So sánh latency dưới tải dựa trên các lượt 300 request ở mục 2.

---

## 4. Observability stack (production)

Stack chạy bằng Compose project `k5-day14-observability` trên Docker Desktop. Nginx dùng cổng host `18080` vì Windows đang sử dụng `8080`. Các cổng quan sát chỉ được bind vào loopback.

### 4.1 Screenshot

- [x] Dashboard Grafana khi đang có tải. [grafana-dashboard.png](screenshots/grafana-dashboard.png)
- [x] Trace chậm trong Jaeger với span gọi mock LLM. [jaeger-slow-trace.png](screenshots/jaeger-slow-trace.png)
- [x] Trace lỗi trong Jaeger với event `exception`. [jaeger-error-trace.png](screenshots/jaeger-error-trace.png)
- [x] `AgentHighErrorRate` và `AgentInstanceDown` đồng thời firing trên trang Alerts. [prometheus-alert-firing.png](screenshots/prometheus-alert-firing.png)

Ở thời điểm truy vấn tức thời Prometheus lúc **17:00:53 (GMT+7)**, Locust chạy **30 user** với ramp-up **5 user/giây**. `POST /ask` đạt **18,673 req/s**, tỷ lệ lỗi 5xx **0,389%**, **5** request đang xử lý và **2** replica đang up. p95 là **292,763 ms**, so với avg **231,537 ms**. Khoảng chênh **61,226 ms** cho thấy phần đuôi chậm hơn mức chờ trung bình. Ảnh Grafana hiển thị p95 **293,81 ms** ở mẫu cuối trên lưới thời gian của dashboard.

Hai replica nhận lần lượt **9,382 req/s** và **9,291 req/s**, tương đương khoảng **50,2%** và **49,8%** tổng tải `/ask`. Input đạt **1365,836 token/s**, output **727,164 token/s**. Input gồm system prompt, câu hỏi và context retrieval, còn output là nội dung câu trả lời. Panel token bật stacking nên đọc giá trị từng series khi so sánh.

Gọi `GET /metrics` qua Nginx trả **404**. Nginx chặn đường dẫn này ở proxy. Prometheus scrape trực tiếp từng agent qua mạng Docker. [Cấu hình Nginx](06-lab-complete/benchmark-observability/production/nginx/nginx.conf), [cấu hình scrape](06-lab-complete/benchmark-observability/production/prometheus/prometheus.yml)

### 4.2 Thí nghiệm "phá hệ thống"

`promtool test rules /p/alert_rules_test.yml` trên image Prometheus của stack trả `SUCCESS`.

| # | Thay đổi | Alert nào firing | Thời gian từ lúc đổi → firing | Panel nào phản ánh rõ nhất |
|---|---|---|---|---|
| A | `MOCK_ERROR_RATE=0.2` | `AgentHighErrorRate` | 88,8 giây | Error rate `/ask` |
| B | `MOCK_SLOW_RATE=0.3` | Không chạy trong CP8 | — | Latency `/ask` |
| C | `LLM_MODEL=mock-llm-large` | Không chạy trong CP8 | — | Cost burn rate |
| D | `docker pause` 1 instance | `AgentInstanceDown` | 38,3 giây | Instances up |
| E | `AGENT_VERSION=v1` | Đánh giá chất lượng bằng eval ở CP7 | — | Phiên bản đang chạy, retrieval hit ratio |

Các alert hạ tầng đo HTTP, latency, việc scrape và chi phí. Chúng không đối chiếu nội dung câu trả lời với đáp án. Để phát hiện suy giảm chất lượng khi chuyển sang v1, chạy eval trên golden dataset trước triển khai và chạy định kỳ với câu hỏi đại diện trong production. CP7 đã đo v1 đạt **1/23**, trong khi v2 đã sửa đạt **23/23**.

Thời gian đo từ lúc thực hiện thay đổi đến lần đầu API Prometheus báo `firing`, với chu kỳ kiểm tra 2 giây. Ở A, lỗi 5xx đạt **19,50%** khi alert firing. Rule yêu cầu tỷ lệ lỗi vượt 5% liên tục trong 1 phút, cộng thêm thời gian thay container và tích lũy mẫu. Ở D, mình giữ A hoạt động và pause replica `172.21.0.7:8000`. Replica vẫn có trong DNS nhưng Prometheus ghi `up=0`, đủ 30 giây thì alert firing. Khi chụp, cả hai alert đang firing. `LLMCostBurnRateHigh` cũng firing do tải benchmark đẩy tốc độ chi phí mô phỏng trên ngưỡng. [Alert rules](06-lab-complete/benchmark-observability/production/prometheus/alert_rules.yml)

### 4.3 Debug bằng trace

Trace chậm nhất trong 113 trace thành công khớp log ở lần truy vấn Jaeger có `trace_id` là `80e8bc37637695a06218a248b73bb085`. Span gốc `POST /ask` mất **1953,235 ms**. Trong các bước của agent, `chat mock-llm-small` mất **1679,462 ms** (**85,98%** tổng thời gian), còn retrieval mất **84,673 ms**. Đối chiếu theo `trace_id` tìm được dòng `llm_call` sau. [Jaeger Query API](https://www.jaegertracing.io/docs/2.23/architecture/apis/#trace-retrieval-apis)

```json
{"ts": "2026-11-26T09:55:51.800223+00:00", "level": "INFO", "service": "observable-agent", "instance": "a3562ab6bf2c", "event": "llm_call", "trace_id": "80e8bc37637695a06218a248b73bb085", "span_id": "48cb93217ab64142", "request_id": "2a397ae347a1", "model": "mock-llm-small", "agent_version": "v2", "input_tokens": 74, "output_tokens": 37, "cost_usd": 3.3e-05, "llm_ms": 1678.5}
```

Trace lỗi `8043cda85391a2b7c530ac3cb18c84e8` mất **105,561 ms**. Span `chat mock-llm-small` mất **87,683 ms**, mang trạng thái lỗi và event `exception` do mock upstream trả lỗi 503. Log `llm_error` có cùng ID.

```json
{"ts": "2026-11-26T09:56:09.550075+00:00", "level": "INFO", "service": "observable-agent", "instance": "a3562ab6bf2c", "event": "llm_error", "trace_id": "8043cda85391a2b7c530ac3cb18c84e8", "span_id": "33846571a66e237d", "request_id": "96736f1ba9d4", "error": "Upstream LLM error: 503 Service Unavailable (mock)"}
```

---

## 5. Benchmark scaling (production, Locust headless, 100 users, 2 phút)

Chạy `locust --headless -u 100 -r 10 -t 2m` cho mỗi cấu hình, cùng workload qua Nginx và cấu hình mặc định của mock. Sau khi tăng lên ba replica, chờ 15 giây cho Nginx và Prometheus cập nhật DNS. Bảng dùng dòng `Aggregated`, gồm `POST /ask` và `GET /health`. [CSV một replica](benchmark-results/scale_1_stats.csv), [CSV ba replica](benchmark-results/scale_3_stats.csv)

| Số instance | RPS | p50 (ms) | p95 (ms) | p99 (ms) | Failures |
|---|---|---|---|---|---|
| 1 | 66,14 | 190 | 280 | 1700 | 68/7914 (0,86%) |
| 3 | 65,81 | 190 | 220 | 1700 | 66/7813 (0,84%) |

Riêng `/ask`, p95 giảm từ **290 ms** xuống **230 ms**, còn RPS gần như giữ nguyên (**60,11 → 60,30**). p99 vẫn là **1700 ms**. Tăng replica giúp giảm phần chờ ở p95 trong lượt đo này, nhưng phần đuôi vẫn bị chi phối bởi các lần mock LLM chạy chậm. Workload dùng cùng 100 người dùng ảo với thời gian nghỉ 0,5–2 giây nên mức tải phát vào cũng bị giới hạn. Hai lượt đo này chưa xác định công suất tối đa của từng cấu hình.

---

## 6. Kết luận

1. Báo cáo p95 và p99 cùng nhau giúp thấy nhóm request chậm dù latency trung bình còn thấp.
2. Đo RPS với nhiều mức concurrency giúp phát hiện khi tăng tải không còn tăng throughput.
3. Quality gate và chi phí trên mỗi câu đúng giúp đánh giá cùng lúc chất lượng và chi phí của thay đổi retrieval.

Khi triển khai thật, theo dõi thêm tỷ lệ retrieval không tìm thấy tài liệu và cảnh báo nếu tỷ lệ đó tăng kéo dài. Metric này có thể phát hiện dữ liệu retrieval bị thiếu trước khi có đủ phản hồi của người dùng để đánh giá chất lượng.
