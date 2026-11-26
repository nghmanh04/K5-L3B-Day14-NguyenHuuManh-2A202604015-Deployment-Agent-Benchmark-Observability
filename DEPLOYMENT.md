# Deployment Information

## Status

The agent is deployed on Render at the public URL below. The production health and Redis readiness checks pass.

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

An authenticated `/ask` request has not yet been verified because the API key is kept in Render and was not provided to this workspace.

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

The local checker accepts `--public-url` for a public `/health` check; it does not test the cloud `/ready` or authenticated `/ask` endpoints. The remaining cloud check is an authenticated `/ask` request using the API key on the user's own machine.

## Deployment source

The Web Service runs the Dockerfile in `06-lab-complete/`. The repository also includes `06-lab-complete/render.yaml` for Blueprint based deployment.

## Screenshots

Local benchmark and observability screenshots are in `screenshots/`. The public production health and readiness results are recorded above. A Render dashboard screenshot and authenticated `/ask` evidence have not been captured.
