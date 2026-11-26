# Deployment Information

## Status

The agent is deployed on Render at the public URL below. The deployment is live, but the readiness check currently fails because Redis is unavailable. The service also reports `environment=development`, so the Render environment configuration still needs to be applied.

## Public URL

https://k5-l3b-day14-nguyenhuumanh-2a202604015.onrender.com

## Verified endpoints

Checked on 2026-11-26 (Asia/Saigon):

| Request | Result | Meaning |
| --- | --- | --- |
| `GET /health` | 200, `{"status":"ok","environment":"development"}` | Web service is running; production mode is not set. |
| `GET /ready` | 503, `Redis unavailable` | Redis connection is not working. |
| `POST /ask` without `X-API-Key` | 401 | API authentication rejects an unauthenticated request. |

An authenticated `/ask` request and production readiness have not yet been verified.

## Render configuration to finish

In the Web Service's **Environment** page, set:

- `ENVIRONMENT=production`
- `REDIS_URL` to the **Internal URL** shown under **Connect** for the Render Key Value service (in the same region as the Web Service).
- `AGENT_API_KEY` to a strong secret if it is not already set. Keep its value out of this repository and chat.
- `RATE_LIMIT_PER_MINUTE=10`
- `DAILY_BUDGET_USD=1.0`

Choose **Save, rebuild, and deploy**. Then verify `/health` reports `production`, `/ready` returns 200, unauthenticated `/ask` returns 401, and an authenticated `/ask` request returns 200. The local checker accepts `--public-url` for a public `/health` check; it does not test the cloud `/ready` or authenticated `/ask` endpoints.

## Deployment source

The Web Service runs the Dockerfile in `06-lab-complete/`. The repository also includes `06-lab-complete/render.yaml` for Blueprint based deployment.

## Screenshots

Local benchmark and observability screenshots are in `screenshots/`. Render dashboard and completed production verification screenshots are pending successful Redis configuration.
