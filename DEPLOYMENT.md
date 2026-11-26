# Deployment Information

## Status

The agent is deployed on Render at the public URL below. The production health, Redis readiness, and authenticated API checks pass.

## Public URL

https://k5-l3b-day14-nguyenhuumanh-2a202604015.onrender.com

## Platform

Render Web Service with a Render Key Value instance for Redis.

## Verified endpoints

Checked on 2026-11-26 (Asia/Saigon):

| Request | Result | Meaning |
| --- | --- | --- |
| `GET /health` | 200, `{"status":"ok","environment":"production"}` | Web service is running in production mode. |
| `GET /ready` | 200, `{"ready":true}` | Redis is reachable from the Web Service. |
| `POST /ask` without `X-API-Key` | 401 | API authentication rejects an unauthenticated request. |
| `POST /ask` with the configured `X-API-Key` and `{"question":"hello","user_id":"string"}` | 200, JSON answer | The account owner ran this request in the public `/docs` UI and provided a screenshot of the response. |

The authenticated response was observed in the account owner's screenshot on 2026-11-26 at 10:35:41 GMT. The API key was not shared or recorded.

The machine-readable results are saved in `reports/render_smoke.json`.

## Test commands

```powershell
$base = 'https://k5-l3b-day14-nguyenhuumanh-2a202604015.onrender.com'
Invoke-RestMethod "$base/health"
Invoke-RestMethod "$base/ready"

# In a local PowerShell session that already has the matching AGENT_API_KEY:
Invoke-RestMethod "$base/ask" -Method Post `
  -Headers @{'X-API-Key'=$env:AGENT_API_KEY} `
  -ContentType 'application/json' -Body '{"user_id":"test","question":"Hello"}'
```

## Render configuration

The Web Service requires these Environment settings. The public checks confirm `ENVIRONMENT` and Redis connectivity, but masked dashboard values for the other variables were not independently verified:

- `ENVIRONMENT=production`
- `REDIS_URL` to the **Internal URL** shown under **Connect** for the Render Key Value service (in the same region as the Web Service).
- `AGENT_API_KEY` to a strong secret if it is not already set. Keep its value out of this repository and chat.
- `RATE_LIMIT_PER_MINUTE=10`
- `DAILY_BUDGET_USD=1.0`

The local checker accepts `--public-url` for a public `/health` check; it does not test the cloud `/ready` or authenticated `/ask` endpoints. Those endpoints were verified separately as recorded above.

## Deployment source

The Web Service runs the Dockerfile in `06-lab-complete/`. The repository also includes `06-lab-complete/render.yaml` for Blueprint based deployment.

## Screenshots

- [Service running in production](screenshots/running.png)
- [Redis readiness](screenshots/ready.png)
- Local benchmark and observability screenshots are also in `screenshots/`.

The account owner provided an authenticated `/ask` response screenshot in the conversation; a copy and a Render dashboard screenshot have not yet been saved in this repository.
