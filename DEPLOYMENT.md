# Deployment Information

## Public URL

[https://k5-day14-agent-8835f3db.up.railway.app](https://k5-day14-agent-8835f3db.up.railway.app)

## Platform

Agent Part 6 và Redis chạy trên Railway Trial trong environment `production` của project `mellow-vibrancy`. Service agent build Dockerfile từ `06-lab-complete/`, dùng health check `/health` và kết nối Redis qua mạng nội bộ. Deployment agent `99d5637b-4deb-43f3-9264-ec8a9d8c47e6` và deployment Redis đều ở trạng thái `SUCCESS`. [Project Railway](https://railway.com/project/8835f3db-305c-4395-95b0-7d94418338a7), [Dockerfile](06-lab-complete/Dockerfile), [Railway Redis](https://docs.railway.com/databases/redis)

Repo có cấu hình IaC cho project Railway mới và Blueprint Render Free phục vụ so sánh hai nền tảng. [Railway IaC](06-lab-complete/.railway/railway.ts), [Blueprint Render](06-lab-complete/render.yaml)

## Test Commands

Trong PowerShell, đặt `$base` thành URL HTTPS của agent và nạp `AGENT_API_KEY` vào biến môi trường trước khi chạy. Các lệnh sau chỉ in mã HTTP.

```powershell
$base = 'https://k5-day14-agent-8835f3db.up.railway.app'

curl.exe -sS -o NUL -w '%{http_code}\n' "$base/health"
curl.exe -sS -o NUL -w '%{http_code}\n' "$base/ready"
'{"question":"Hello"}' | curl.exe -sS -o NUL -w '%{http_code}\n' --json '@-' "$base/ask"
'{"question":"Hello"}' | curl.exe -sS -o NUL -w '%{http_code}\n' --json '@-' -H "X-API-Key: $env:AGENT_API_KEY" "$base/ask"
```

| Kiểm tra | Mã dự kiến | Kết quả cloud |
| --- | --- | --- |
| `GET /health` | 200 | 200 |
| `GET /ready` | 200 | 200 |
| `POST /ask` thiếu API key | 401 | 401 |
| `POST /ask` có API key hợp lệ | 200 | 200 |

Kiểm tra trước triển khai đã chạy bốn lệnh này qua Docker Compose trên cổng local `18083`. Kết quả lần lượt là `200, 200, 401, 200`.

## Environment Variables

| Biến | Cấu hình trên service agent |
| --- | --- |
| `AGENT_API_KEY` | Secret riêng trong tab Variables của service agent |
| `REDIS_URL` | Tham chiếu nội bộ `${{Redis.REDIS_URL}}` |
| `ENVIRONMENT` | `production` |
| `PORT` | `8000`, khớp cổng đích của domain |
| `RATE_LIMIT_PER_MINUTE` | `10` mặc định |
| `DAILY_BUDGET_USD` | `1.00` mặc định |

[Biến Railway](https://docs.railway.com/variables), [cấu hình mẫu của agent](06-lab-complete/.env.example)

## Screenshots

- Trạng thái hai service trong project, ghi từ Railway CLI. [dashboard.png](screenshots/dashboard.png)
- Deployment agent và phản hồi từ hai endpoint probe public. [running.png](screenshots/running.png)
- Bốn mã HTTP thực tế từ `curl.exe`. [test.png](screenshots/test.png)
