# Day 14 Lab - Mission Answers

## Part 1 — Localhost vs Production

### Exercise 1.1 — Anti-pattern trong bản develop

1. API key và thông tin đăng nhập cơ sở dữ liệu nằm trong mã nguồn. Nếu dùng thông tin thật, người có quyền đọc repo hoặc lịch sử Git có thể lấy chúng. Xóa giá trị ở commit mới vẫn để lại bản cũ trong lịch sử. [`develop/app.py`, dòng 15–18](01-localhost-vs-production/develop/app.py#L15-L18)
2. `print()` ghi cả API key, câu hỏi và câu trả lời. Log thường được chuyển đến hệ thống tập trung, làm tăng số nơi lưu và số người có thể đọc dữ liệu nhạy cảm. [`develop/app.py`, dòng 30–39](01-localhost-vs-production/develop/app.py#L30-L39)
3. Các giá trị cấu hình nằm trong mã và cổng `8000` được cố định khi khởi động. Nếu nền tảng cấp cổng khác qua `PORT`, ứng dụng có thể chạy nhưng nền tảng gọi sai cổng. [`develop/app.py`, dòng 20–22](01-localhost-vs-production/develop/app.py#L20-L22), [dòng 47–54](01-localhost-vs-production/develop/app.py#L47-L54)
4. Server chỉ bind vào `localhost`. Khi chạy trong container, proxy bên ngoài container không thể truy cập qua địa chỉ mạng của container. [`develop/app.py`, dòng 49–54](01-localhost-vs-production/develop/app.py#L49-L54)
5. `reload=True` luôn bật, khiến Uvicorn theo dõi thay đổi mã và có thể khởi động lại worker khi file thay đổi. Tính năng này phục vụ phát triển, còn production cần kiểm soát thời điểm khởi động lại. [`develop/app.py`, dòng 49–54](01-localhost-vs-production/develop/app.py#L49-L54)
6. App chỉ khai báo `/` và `/ask`, thiếu endpoint riêng cho liveness và readiness. Nền tảng thiếu tín hiệu để phân biệt tiến trình đang phản hồi với instance đã sẵn sàng nhận lưu lượng. [`develop/app.py`, dòng 25–43](01-localhost-vs-production/develop/app.py#L25-L43)
7. App khởi tạo FastAPI mà không có hook `lifespan` để quản lý quá trình tắt ở cấp ứng dụng. Khi bổ sung kết nối hoặc tác vụ nền, ứng dụng cần một nơi để đóng hoặc dừng chúng có kiểm soát. [`develop/app.py`, dòng 9–13](01-localhost-vs-production/develop/app.py#L9-L13)

### Exercise 1.2 — Chạy bản develop

Chạy `python app.py` trong `01-localhost-vs-production/develop/` bằng Python 3.11 trên Windows, rồi gửi HTTP request tới cổng 8000. `POST /ask` với JSON theo ví dụ trong `CODE_LAB.md` trả `422`, với lỗi thiếu `["query", "question"]`. Chữ ký `ask_agent(question: str)` nhận `question` từ query string. [`develop/app.py`, dòng 29–36](01-localhost-vs-production/develop/app.py#L29-L36)

Lệnh PowerShell tương đương với request thành công đã kiểm tra:

```powershell
curl.exe -i -X POST "http://localhost:8000/ask?question=Hello"
```

Kết quả thực tế:

```text
POST /ask?question=Hello -> 200
{"answer": "Đây là câu trả lời từ AI agent (mock). Trong production, đây sẽ là response từ OpenAI/Anthropic."}

GET /health -> 404
{"detail": "Not Found"}
```

### Exercise 1.3 — So sánh develop và production

| Tính năng | Develop | Production | Vì sao quan trọng? |
| --- | --- | --- | --- |
| Cấu hình và secret | Khai báo API key, thông tin DB và các giá trị cấu hình trong mã. [Dòng 15–22](01-localhost-vs-production/develop/app.py#L15-L22) | `Settings` đọc cấu hình qua `os.getenv()` và kiểm tra `AGENT_API_KEY` khi `ENVIRONMENT=production`. [`config.py`, dòng 14–50](01-localhost-vs-production/production/config.py#L14-L50) | Cùng một bản build dùng được ở nhiều môi trường. Có thể cấp và xoay vòng secret qua cấu hình triển khai mà không đưa giá trị vào Git. |
| Địa chỉ, cổng và reload | Bind `localhost:8000` và luôn bật reload. [Dòng 47–54](01-localhost-vs-production/develop/app.py#L47-L54) | Uvicorn dùng `settings.host`, `settings.port` và `settings.debug`. Mặc định bind `0.0.0.0:8000` và tắt reload. [`app.py`, dòng 192–199](01-localhost-vs-production/production/app.py#L192-L199), [`config.py`, dòng 16–19](01-localhost-vs-production/production/config.py#L16-L19) | Container nhận được kết nối qua proxy và có thể dùng cổng do nền tảng cấp. Tắt reload giúp tránh các lần khởi động lại do theo dõi file. |
| Health check | Chỉ có `/` và `/ask`. [Dòng 25–43](01-localhost-vs-production/develop/app.py#L25-L43) | `/health` báo ứng dụng còn phản hồi. `/ready` đọc cờ `is_ready` và trả `503` khi cờ này là `False`. [Dòng 135–161](01-localhost-vs-production/production/app.py#L135-L161) | Liveness giúp nền tảng phát hiện tiến trình không phản hồi để cân nhắc khởi động lại. Readiness giúp bộ cân bằng tải chỉ gửi request đến instance đã sẵn sàng. |
| Logging | Dùng `print()` cho toàn bộ câu hỏi, câu trả lời và API key. [Dòng 30–39](01-localhost-vs-production/develop/app.py#L30-L39) | Dùng `logging` và `json.dumps()` cho các sự kiện request/response, ghi độ dài và IP client thay cho nội dung và API key. [Dòng 110–122](01-localhost-vs-production/production/app.py#L110-L122) | Trường có cấu trúc giúp lọc và tổng hợp sự kiện. Bỏ API key khỏi log giúp giảm nguy cơ rò rỉ thông tin xác thực. |
| Graceful shutdown | Dựa vào cơ chế dừng của Uvicorn, app không đăng ký `lifespan` riêng. [Dòng 9–13](01-localhost-vs-production/develop/app.py#L9-L13) | Uvicorn điều phối quá trình dừng. Hook `lifespan` của app đặt lại `is_ready = False` và có phần mô phỏng cleanup. [Dòng 39–74](01-localhost-vs-production/production/app.py#L39-L74) | Khi deploy lại hoặc thu hẹp số instance, graceful shutdown cho request đang xử lý thời gian hoàn tất và cho ứng dụng cơ hội giải phóng tài nguyên. |

**Kết quả chạy bản production.** Chạy `python app.py` trong thư mục `production/` với các biến môi trường được truyền trực tiếp cho tiến trình, gồm `HOST=127.0.0.1`, `PORT=8001`, `DEBUG=false` và `ENVIRONMENT=development`. Cách này phù hợp với `config.py` vì mã mẫu đọc qua `os.getenv()` và không tự nạp `.env`. Lần chạy dùng mock LLM và không cần API key thật.

| Request thực tế | HTTP | Dữ liệu phản hồi |
| --- | --- | --- |
| `POST /ask` với `{"question":"Hello"}` | 200 | `question="Hello"`, `answer="Tôi là AI agent được deploy lên cloud. Câu hỏi của bạn đã được nhận."`, `model="gpt-4o-mini"` |
| `GET /health` | 200 | `status="ok"`, `version="1.0.0"`, `environment="development"`, kèm uptime và timestamp |
| `GET /ready` | 200 | `{"ready": true}` |

Khi gửi Ctrl+Break cho tiến trình production trên Windows, Uvicorn ghi `Application shutdown complete.`.

## Part 2 — Docker Containerization

### Exercise 2.1 — Dockerfile cơ bản

1. **Base image.** Dockerfile dùng `python:3.11` làm nền cho bản develop. [Dockerfile develop, dòng 8](02-docker/develop/Dockerfile#L8)
2. **Working directory.** `WORKDIR /app` đặt thư mục làm việc bên trong container. Các đường dẫn tương đối như đích `.` của `COPY` và file `app.py` của `CMD` được tính từ đó. [Dockerfile develop, dòng 10–30](02-docker/develop/Dockerfile#L10-L30)
3. **Thứ tự copy.** Docker copy `requirements.txt` rồi chạy `pip install` trước khi copy mã ứng dụng. Khi chỉ sửa mã, Docker có thể dùng lại layer cài dependencies. Khi requirements thay đổi, layer cài đặt được build lại. `--no-cache-dir` tắt cache của pip, còn Docker vẫn có thể tái sử dụng layer. [Dockerfile develop, dòng 13–24](02-docker/develop/Dockerfile#L13-L24)
4. **`CMD` và `ENTRYPOINT`.** `ENTRYPOINT` xác định chương trình chính của container. Ở dạng exec, `CMD` cung cấp đối số mặc định cho `ENTRYPOINT` nếu cả hai cùng có mặt. Dockerfile mẫu chỉ có `CMD ["python", "app.py"]`, nên đối số sau tên image trong `docker run` có thể thay lệnh mặc định. Có thể đổi `ENTRYPOINT` bằng cờ `--entrypoint`. [Dockerfile develop, dòng 29–30](02-docker/develop/Dockerfile#L29-L30)

### Exercise 2.2 — Build và chạy bản develop

Chạy từ gốc repo. Bản develop nhận `question` qua query string. [Handler `/ask`](02-docker/develop/app.py#L20-L22)

```powershell
docker build -f 02-docker/develop/Dockerfile -t my-agent:develop .
docker run -d --rm --name k5-day14-cp2-develop -p 127.0.0.1:8000:8000 my-agent:develop
curl.exe -i http://127.0.0.1:8000/health
curl.exe -i -X POST "http://127.0.0.1:8000/ask?question=What%20is%20Docker%3F"
```

| Request thực tế | HTTP | Phản hồi |
| --- | --- | --- |
| `GET /health` | 200 | `{"status":"ok","uptime_seconds":0.3,"container":true}` |
| `POST /ask?question=What%20is%20Docker%3F` | 200 | `{"answer":"Container là cách đóng gói app để chạy ở mọi nơi. Build once, run anywhere!"}` |

`docker logs --tail 8 k5-day14-cp2-develop` ghi nhận hai endpoint trả `200`. `docker exec k5-day14-cp2-develop pwd` in `/app`. Sau khi test, `docker stop k5-day14-cp2-develop` dừng container và cờ `--rm` tự xóa container đó.

### Exercise 2.3 — Multi-stage build

- **Builder.** Từ `python:3.11-slim`, cài `gcc` và `libpq-dev` để build dependencies, rồi chạy `pip install --user` để cài packages vào `/root/.local`. [Dockerfile production, dòng 16–29](02-docker/production/Dockerfile#L16-L29)
- **Runtime.** Bắt đầu từ một stage `python:3.11-slim` mới, copy packages đã cài và mã ứng dụng, rồi chạy Uvicorn bằng `appuser`. Phần toolchain cài ở builder nằm ngoài image cuối. Chênh lệch dung lượng so với develop đến từ cả base image `slim` và việc tách các công cụ build khỏi runtime. [Dockerfile production, dòng 36–72](02-docker/production/Dockerfile#L36-L72)

```powershell
docker build -f 02-docker/production/Dockerfile -t my-agent:advanced .
docker images --format "table {{.Repository}}:{{.Tag}}\t{{.Size}}" my-agent
docker image inspect --format "{{.Os}}/{{.Architecture}} {{.Size}}" my-agent:develop my-agent:advanced
```

Kết quả đo trên Docker Desktop với image `linux/amd64`.

| Image | `docker images` | Kích thước từ `docker image inspect` |
| --- | ---: | ---: |
| `my-agent:develop` | 1.67 GB | 1,667.79 MB (1,667,792,326 byte) |
| `my-agent:advanced` | 240 MB | 239.82 MB (239,815,445 byte) |

Image production giảm **85,62%**. Tính từ số byte trước khi làm tròn: `(1667792326 - 239815445) / 1667792326 × 100`.

### Exercise 2.4 — Docker Compose qua Nginx

```mermaid
flowchart LR
    Client["Client trên Windows"] -->|"HTTP cổng host 18080"| Nginx
    subgraph Internal["Mạng bridge internal"]
        Nginx["nginx:80"] -->|"Proxy /health và /ask"| Agent["agent:8000 · FastAPI"]
        Agent -.->|"REDIS_URL · chờ healthcheck"| Redis["redis:6379 · cache"]
        Agent -.->|"QDRANT_URL · chờ healthcheck"| Qdrant["qdrant:6333 · vector DB"]
    end
```

Compose khởi động bốn service. Nginx nhận HTTP và chuyển tiếp đến `agent:8000` qua DNS nội bộ. Agent chờ Redis và Qdrant healthy trước khi khởi động. Mũi tên nét đứt biểu diễn URL được truyền qua biến môi trường và điều kiện khởi động. Ở bài này, handler `/ask` gọi mock LLM trực tiếp. [Compose](02-docker/production/docker-compose.yml), [Nginx](02-docker/production/nginx/nginx.conf), [Handler `/ask`](02-docker/production/main.py#L57-L64)

Windows đang sử dụng cổng 80. Lần chạy tạo một `02-docker/production/.env.local` trống và dùng file Compose tạm để đổi cổng publish của Nginx thành `127.0.0.1:18080:80`.

```yaml
services:
  nginx:
    ports: !override
      - "127.0.0.1:18080:80"
```

Các lệnh kiểm tra từ gốc repo dùng `$override` là đường dẫn tới file Compose tạm.

```powershell
$composeArgs = @('compose', '-p', 'k5-day14-docker', '-f', '02-docker/production/docker-compose.yml', '-f', $override)
docker @composeArgs up --build --wait --wait-timeout 90
docker @composeArgs ps
curl.exe -i http://127.0.0.1:18080/health
'{"question":"Explain microservices"}' | curl.exe -i --json '@-' http://127.0.0.1:18080/ask
docker @composeArgs down -v
```

`docker compose ps` cho thấy Nginx đang chạy, còn agent, Redis và Qdrant đều ở trạng thái `healthy`. Hai phản hồi thực tế đều có header `Server: nginx`.

| Request qua Nginx | HTTP | Phản hồi |
| --- | --- | --- |
| `GET /health` | 200 | `status="ok"`, `uptime_seconds=4.0`, `version="2.0.0"`, kèm timestamp |
| `POST /ask` với `{"question":"Explain microservices"}` | 200 | `{"answer":"Đây là câu trả lời từ AI agent (mock). Trong production, đây sẽ là response từ OpenAI/Anthropic."}` |

Sau khi kiểm tra, `docker compose down -v` đã dừng stack và xóa các volume tạo cho lần chạy. Hai file tạm cũng đã được xóa.

## Part 3 — Cloud Deployment (CP6)

### Exercise 3.1 — Railway

Agent Part 6 đã triển khai lên Railway Trial bằng Dockerfile trong `06-lab-complete/`. Redis chạy cùng project trên mạng nội bộ. Qua URL public, `GET /health` và `GET /ready` đều trả `200`, `POST /ask` thiếu key trả `401` và có key hợp lệ trả `200`. [URL public](https://k5-day14-agent-8835f3db.up.railway.app), [Thông tin triển khai và ảnh minh chứng](DEPLOYMENT.md)

### Exercise 3.2 — So sánh Railway và Render

| Hạng mục | Railway | Render |
| --- | --- | --- |
| Phạm vi cấu hình | `railway.toml` của Part 6 mô tả cách build và deploy một service. | Blueprint `render.yaml` mô tả danh sách tài nguyên, nên có thể khai báo web service và Redis tương thích trong cùng file. |
| Build và khởi động | Part 6 khai báo `builder = "DOCKERFILE"`. Dockerfile chứa lệnh chạy Uvicorn theo `PORT`. | Mẫu trong repo dùng `runtime: python`, `buildCommand` để cài dependencies và `startCommand` để chạy Uvicorn. Nếu triển khai Dockerfile Part 6, Blueprint có thể dùng `runtime: docker` và `rootDir: 06-lab-complete`. |
| Health check | `healthcheckPath = "/health"` trong cấu hình TOML của lab. | `healthCheckPath: /health` trong YAML của web service. |
| Redis và secret | Tạo Redis riêng trong project. Service agent dùng tham chiếu tới `REDIS_URL` của Redis và nhận `AGENT_API_KEY` từ biến môi trường Railway. | Blueprint có thể dùng `type: keyvalue` và `fromService` để cấp URL nội bộ. `generateValue: true` sinh secret, còn `sync: false` yêu cầu nhập giá trị khi tạo Blueprint. |

Đối với project Railway mới, `.railway/railway.ts` khai báo cả agent và Redis theo Infrastructure as Code. File TOML ở Part 6 phục vụ yêu cầu của lab. Blueprint Render của Part 6 khai báo web service và Key Value cùng vùng để agent dùng URL nội bộ. [IaC Part 6](06-lab-complete/.railway/railway.ts), [TOML Part 6](06-lab-complete/railway.toml), [Blueprint Render Part 6](06-lab-complete/render.yaml), [Railway Config as Code](https://docs.railway.com/config-as-code), [Render Blueprint](https://render.com/docs/blueprint-spec)

### Exercise 3.3 — Pipeline Cloud Run

1. Cloud Build cài dependencies và chạy `pytest tests/`. Script mẫu có `echo` sau pytest và thiếu `set -e`, nên lỗi test có thể bị che bởi mã thoát của lệnh cuối.
2. Bước build tạo image với hai tag `$COMMIT_SHA` và `latest`, rồi bước push đẩy cả hai tag lên registry.
3. Bước deploy dùng tag theo commit để cập nhật service `ai-agent` trên Cloud Run tại `asia-southeast1`. Lệnh deploy đặt biến môi trường production và tham chiếu Secret Manager.
4. File `service.yaml` là mô tả khai báo riêng cho Cloud Run. File đặt concurrency 80, scale từ 1 đến 10 instance, probe `/health` và `/ready`, cùng tham chiếu secret.

[Pipeline Cloud Build](03-cloud-deployment/production-cloud-run/cloudbuild.yaml), [Cloud Run service](03-cloud-deployment/production-cloud-run/service.yaml)

## Part 4 — API Security (CP3)

Chạy lần lượt hai app mẫu bằng `python -m uvicorn app:app --host 127.0.0.1 --port 8000` từ thư mục tương ứng. Các đoạn dưới trích mã trạng thái, header liên quan và body từ kết quả `curl.exe -i`.

### Exercise 4.1 — Xác thực bằng API key

`POST /ask` gắn dependency `verify_api_key`. Dependency đọc header `X-API-Key` và so sánh với giá trị cấu hình. Thiếu key trả `401`, key sai trả `403`, key đúng cho phép xử lý JSON. Để xoay vòng key, cập nhật `AGENT_API_KEY` trong cấu hình triển khai, khởi động lại tiến trình để đọc giá trị mới và cập nhật client. Bản mẫu chỉ chấp nhận một key tại một thời điểm. [App develop, dòng 35–53](04-api-gateway/develop/app.py#L35-L53), [handler `/ask`](04-api-gateway/develop/app.py#L67-L80)

```http
HTTP/1.1 401 Unauthorized
content-type: application/json

{"detail":"Missing API key. Include header: X-API-Key: <your-key>"}
```

```http
HTTP/1.1 403 Forbidden
content-type: application/json

{"detail":"Invalid API key."}
```

```http
HTTP/1.1 200 OK
content-type: application/json

{"question":"Hello","answer":"Agent đang hoạt động tốt! (mock response) Hỏi thêm câu hỏi đi nhé."}
```

### Exercise 4.2 — Lấy và dùng JWT

Gọi `POST /auth/token` bằng tài khoản demo `student` và nhận `200`. Server ký JWT bằng HS256 với định danh người dùng, vai trò, thời điểm cấp và hạn 60 phút. Client gửi JWT qua `Authorization: Bearer <token>`. Server xác minh chữ ký và hạn trước khi đọc định danh, vai trò. Lần chạy dùng giá trị `JWT_SECRET` tạm cho tiến trình local. [Endpoint cấp token](04-api-gateway/production/app.py#L105-L118), [xác thực JWT](04-api-gateway/production/auth.py#L22-L67)

```http
HTTP/1.1 200 OK

{"access_token":"[REDACTED]","token_type":"bearer","expires_in_minutes":60,"hint":"Include in header: Authorization: Bearer [REDACTED]"}
```

Gọi `POST /ask` thiếu Bearer token:

```http
HTTP/1.1 401 Unauthorized
www-authenticate: Bearer
content-type: application/json

{"detail":"Authentication required. Include: Authorization: Bearer <token>"}
```

Request đầu tiên với token vừa cấp:

```http
HTTP/1.1 200 OK
content-type: application/json

{"question":"Explain JWT","answer":"Agent đang hoạt động tốt! (mock response) Hỏi thêm câu hỏi đi nhé.","usage":{"requests_remaining":9,"budget_remaining_usd":1.6e-05}}
```

### Exercise 4.3 — Rate limiting

App dùng cửa sổ trượt 60 giây theo từng username. Mỗi user có một `deque` chứa timestamp của các request đã được limiter chấp nhận. Trước khi kiểm tra quota, limiter bỏ các timestamp ngoài cửa sổ. Role `user` được 10 request/60 giây, role `admin` được 100 request/60 giây qua limiter riêng. [Rate limiter](04-api-gateway/production/rate_limiter.py#L17-L87), [chọn quota theo role](04-api-gateway/production/app.py#L138-L142)

Đã chạy vòng lặp gồm 20 lệnh `curl.exe -i` liên tiếp với cùng token `student`, bắt đầu từ cửa sổ trống. Request có câu hỏi `Explain JWT` ở trên là request 1. Request 1–10 đều trả `200`. Request 11–20 đều trả `429`. Đây là response của request 11:

```http
HTTP/1.1 429 Too Many Requests
x-ratelimit-limit: 10
x-ratelimit-remaining: 0
x-ratelimit-reset: 1795681674
retry-after: 59
content-type: application/json

{"detail":{"error":"Rate limit exceeded","limit":10,"window_seconds":60,"retry_after_seconds":59}}
```

### Exercise 4.4 — Cost guard

- **Mã mẫu.** Trước khi gọi mock LLM, app kiểm tra chi phí đã ghi nhận. Sau khi có câu trả lời, app ước tính token đầu vào và đầu ra, tính chi phí theo đơn giá tương ứng rồi cộng vào usage. Mẫu đặt giới hạn **$1/ngày mỗi user** và **$10 tổng** trong bộ nhớ. Vượt giới hạn user trả `402`, vượt giới hạn tổng trả `503`. Bản ghi user đổi theo ngày, còn bộ đếm tổng của mẫu chỉ khởi tạo khi tạo đối tượng. [Handler `/ask`](04-api-gateway/production/app.py#L138-L162), [CostGuard](04-api-gateway/production/cost_guard.py#L20-L110)
- **Kiểm tra.** Sau 20 request, `GET /me/usage` trả `200` với `requests=10`, `cost_usd=0.000169` và `budget_remaining_usd=0.999831`. Trường cùng tên trong phản hồi `/ask` của mẫu lấy từ `usage.total_cost_usd`. Kiểm tra trực tiếp hai đối tượng `CostGuard` với ngưỡng thấp và chi phí mô phỏng `$0.006` xác nhận nhánh giới hạn user phát sinh `402` và nhánh giới hạn tổng phát sinh `503`. [Payload usage](04-api-gateway/production/cost_guard.py#L112-L125), [payload `/ask`](04-api-gateway/production/app.py#L153-L162)
- **Thiết kế ngân sách $10/tháng.** Dùng Redis với key riêng cho mỗi user và tháng UTC, ví dụ `budget:{user_id}:{YYYY-MM}`. Trước khi gọi LLM, dùng một thao tác nguyên tử để kiểm tra tổng đã dùng cộng chi phí ước tính và giữ trước khoản đó nếu còn ngân sách. Sau khi chạy, đối soát theo usage thực tế hoặc hoàn khoản giữ nếu request thất bại. Tháng mới dùng key mới, còn key cũ có thể đặt TTL để dọn tự động. Rate limit giúp kiểm soát lưu lượng theo thời gian. Cost guard khống chế số tiền tích lũy, kể cả khi từng request đều nằm trong quota tốc độ.

## Part 5 — Scaling & Reliability (CP4)

### Exercise 5.1 — Liveness và readiness

`/health` cho biết tiến trình vẫn phản hồi. `/ready` cho biết instance có thể nhận công việc mới. Khi agent đã kết nối Redis lúc khởi động rồi mất kết nối, `/health` vẫn trả `200` với trạng thái `degraded`, còn `/ready` trả `503` để báo instance chưa thể phục vụ các request cần Redis. [App production, dòng 187–215](05-scaling-reliability/production/app.py#L187-L215)

| Trạng thái Redis | `GET /health` | `GET /ready` |
| --- | --- | --- |
| Redis đang chạy, gọi qua Nginx | `200`, `status="ok"`, `redis_connected=true` | `200`, `ready=true` |
| Redis đã dừng, gọi trực tiếp một replica | `200`, `status="degraded"`, `redis_connected=false` | `503`, `{"detail":"Redis not available"}` |

### Exercise 5.2 — Graceful shutdown

Khi nhận SIGTERM, Uvicorn ngừng nhận kết nối mới, chờ công việc đang chạy rồi gọi giai đoạn shutdown của FastAPI `lifespan`. Ứng dụng có thể dùng giai đoạn này để giải phóng tài nguyên. Bản develop đặt lại cờ readiness trong `lifespan`, còn bản production ghi log khi instance dừng. [Lifespan develop](05-scaling-reliability/develop/app.py#L41-L69), [lifespan production](05-scaling-reliability/production/app.py#L93-L105)

Trong phép thử trực tiếp trên replica `instance-5455af`, gửi SIGTERM đến PID 1 ngay khi Redis đã có câu hỏi của lượt mới và câu trả lời còn đang được xử lý. Client ở replica khác nhận HTTP `200` cho chính request đó. Uvicorn ghi:

```text
INFO:     Shutting down
INFO:     Application shutdown complete.
INFO:     Finished server process [1]
```

Sau bước dừng container riêng bằng Docker, container hiển thị `Exited (137)`. Mã `200`, bản ghi hội thoại và log Uvicorn ở trên là bằng chứng cho lần gửi SIGTERM khi request đang chạy.

### Exercise 5.3 — Stateless design

Nếu lưu session trong RAM của từng replica, request tiếp theo có thể được Nginx chuyển sang replica khác và mất lịch sử mà replica trước đã lưu. Mẫu production dùng cùng Redis, đọc và ghi theo key `session:{session_id}`, gia hạn TTL 3.600 giây khi ghi và giữ tối đa 20 tin nhắn. Mỗi replica có thể dùng cùng `session_id` để lấy lịch sử. Nếu kết nối Redis thất bại ngay khi khởi động, mẫu chuyển sang RAM và mỗi replica lại có lịch sử riêng. [Khởi tạo Redis](05-scaling-reliability/production/app.py#L34-L45), [lưu và đọc session](05-scaling-reliability/production/app.py#L59-L90)

### Exercise 5.4 — Cân bằng tải với Nginx

Từ thư mục `05-scaling-reliability/production/`, tạo `.env.local` trống cho lần chạy và chạy lệnh dưới đây. `$override` là đường dẫn tới file Compose tạm, dùng `ports: !override` cho Nginx với mapping `127.0.0.1:18080:80` vì cổng host 8080 đang được Windows sử dụng.

```powershell
docker compose -p k5-day14-scaling -f docker-compose.yml -f $override up -d --build --scale agent=3 --wait --wait-timeout 90
```

`docker compose ps` cho thấy 3 replica agent và Redis đều healthy, Nginx đang chạy. Nginx chuyển request đến upstream `agent:8000`. Header `X-Served-By` cho biết địa chỉ upstream và trường `served_by` trong JSON cho biết ID của instance trả lời. Cả 10 request `POST /chat` qua Nginx đều trả `200`. [Cấu hình Nginx](05-scaling-reliability/production/nginx.conf#L3-L29)

| Instance | `X-Served-By` | Số request |
| --- | --- | ---: |
| `instance-d083cf` | `172.21.0.4:8000` | 4 |
| `instance-5455af` | `172.21.0.3:8000` | 3 |
| `instance-d7f4c6` | `172.21.0.5:8000` | 3 |

### Exercise 5.5 — Kiểm thử lịch sử hội thoại

Chạy nội dung `test_stateless.py` với URL thay trong bộ nhớ thành `http://127.0.0.1:18080`. Kết quả theo thứ tự request và tổng tin nhắn:

```text
Request 1: [instance-d083cf]
Request 2: [instance-5455af]
Request 3: [instance-d7f4c6]
Request 4: [instance-d083cf]
Request 5: [instance-5455af]
Total requests: 5
Total messages: 10
```

Năm lượt dùng cùng session ID. History có đúng 5 câu hỏi và 5 câu trả lời xen kẽ theo thứ tự, dù ba replica luân phiên xử lý. Phép thử SIGTERM ở trên bổ sung một lượt, nâng history lên 12 tin nhắn. Khi replica đích đã dừng, một replica khác đọc trực tiếp đủ 12 tin nhắn với HTTP `200`. Request đầu qua Nginx sau khi dừng replica hết thời gian chờ 10 giây. Sau khi reload Nginx, cùng endpoint qua proxy trả `200` với đủ 12 tin nhắn. Dữ liệu session còn trong Redis trong suốt phép thử này.

Đã chạy `docker compose -p k5-day14-scaling -f docker-compose.yml -f $override down` để dừng stack và xóa mạng Compose. Các file tạm của lần chạy đã được xóa.

## Part 6 — Final Project (CP5)

Đã chạy `python check_production_ready.py` ở chế độ đầy đủ trong môi trường Linux trên Docker Desktop. Đây là phần checklist từ kết quả chấm.

```text
  📋 Checklist Deliverable
     ✅ Dockerfile (multi-stage, < 500 MB)
     ✅ docker-compose.yml (agent + redis)
     ✅ .dockerignore
     ✅ Health check endpoint (GET /health)
     ✅ Readiness endpoint (GET /ready)
     ✅ API Key authentication
     ✅ Rate limiting
     ✅ Cost guard
     ✅ Config từ environment variables
     ✅ Structured logging
     ✅ Graceful shutdown
     ✅ Public URL ready (Railway / Render config)
----------------------------------------------------------------
  Result: 12/12 tiêu chí đạt · 41/41 checks passed
  🎉 PASS 12/12 — PRODUCTION READY! Deploy nào!
```

Lần kiểm tra đầy đủ trước khi đóng gói CP8 tiếp tục báo `PASS 12/12` với **43/43 checks**, gồm hai kiểm tra bổ sung cho Blueprint Render.

- **Health và readiness.** Khi Redis không kết nối được, `/health` vẫn trả `200` để báo tiến trình còn sống. `/ready` trả `503` để ngừng chuyển lưu lượng tới instance đang thiếu Redis. Khi Redis hoạt động, `/ready` trả `200`. [App FastAPI](06-lab-complete/app/main.py)
- **API key và quota.** Thiếu hoặc sai key trả `401`. Giới hạn theo key dùng cửa sổ trượt 60 giây trong Redis và trả `429` kèm `Retry-After`. Bộ chấm xác nhận quota vẫn còn sau khi restart agent. Với Compose ở `PORT=18081`, 24 request đồng thời cho đúng 10 phản hồi `200` và 14 phản hồi `429`. Câu hỏi bị thiếu hoặc chỉ chứa khoảng trắng trả `422`. [Xác thực](06-lab-complete/app/auth.py), [rate limiter](06-lab-complete/app/rate_limiter.py)
- **Ngân sách.** Cost guard dùng ngân sách tổng theo ngày UTC. Mỗi request giữ trước chi phí tối đa của câu trả lời mock trong Redis, rồi đối soát theo phần thực tế đã dùng. Khi phần còn lại không đủ cho request, app trả `402`. Với ngân sách thử `0.00002 USD`, 12 request đồng thời cho 1 phản hồi `200` và 11 phản hồi `402`. Redis ghi nhận chi phí thực tế của request thành công là `0.00000945 USD`. [Cost guard](06-lab-complete/app/cost_guard.py)
- **Docker và shutdown.** Bộ chấm báo image **273 MB**. Khi nhận SIGTERM, request đang xử lý vẫn trả `200` và tiến trình thoát mã `0`. `docker stop` hoàn tất trong **0,8 giây**, mã thoát `0`. [Dockerfile](06-lab-complete/Dockerfile)
- **Cấu hình triển khai.** Đã chọn Railway, dùng Dockerfile và health check `/health`. URL public sẽ được kiểm tra ở CP6. [Cấu hình Railway](06-lab-complete/railway.toml)
