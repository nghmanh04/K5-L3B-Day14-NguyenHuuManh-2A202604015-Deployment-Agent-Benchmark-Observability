# Deployment Information

## Status

Deployment configuration is prepared in `06-lab-complete/`. No public service has been deployed from this workspace, so there is no URL or cloud screenshot to report.

## Target

Railway (`06-lab-complete/railway.toml`) or Render (`06-lab-complete/render.yaml`). The service requires a reachable Redis instance; `/health` is the liveness endpoint and `/ready` verifies Redis connectivity.

## Environment variables

- `PORT` — supplied by the platform (default 8000 locally)
- `ENVIRONMENT` — `production`
- `AGENT_API_KEY` — generate/set as a platform secret; never commit the value
- `REDIS_URL` — private connection URL for the provisioned Redis service
- `RATE_LIMIT_PER_MINUTE` — defaults to 10
- `DAILY_BUDGET_USD` — defaults to 1.0

## Deploy steps

1. Create a Redis service and copy its private URL into the agent service’s `REDIS_URL` setting.
2. Deploy the `06-lab-complete/` directory using its Dockerfile.
3. Set a strong `AGENT_API_KEY` in the platform’s secret/environment settings.
4. After deployment, record the public URL here and verify `/health` and `/ready` return 200, unauthenticated `/ask` returns 401, and authenticated `/ask` returns 200.

## Public URL

Not deployed.

## Screenshots

Not available; deployment has not been run.
