# Day 14 Lab — Mission Answers

> Checkpoints were run locally wherever possible. The final agent is also deployed on Render; its public health, readiness, and unauthenticated API checks are recorded below.

## CP0 — Setup

- Repository workspace: `K5-L3B-Day14-NguyenHuuManh-2A202604015-Deployment-Agent-Benchmark-Observability`.
- Python: `3.14.4` in WSL2 Ubuntu 26.04.1 (using Python 3.11+ per lab requirement).
- Docker Desktop: `29.9.3`; Compose: `v5.7.0`.
- Production checker successfully built and ran its container, confirming Docker connectivity.

## Part 1 — Localhost vs Production

### Exercise 1.1 — Anti-patterns in `01-localhost-vs-production/develop/app.py`

1. API key is hard-coded in the source (`OPENAI_API_KEY`).
2. Database credentials are hard-coded in `DATABASE_URL`.
3. `DEBUG = True` is fixed in code, so production behavior cannot be configured safely.
4. The endpoint logs the API key, which can expose credentials in logs.
5. `print` is used instead of structured application logging.
6. There are no `/health` or `/ready` endpoints.
7. Uvicorn binds to `localhost`, so a container or external load balancer cannot reach it.
8. Port 8000 and reload mode are hard-coded.

### Exercise 1.2 — Run the basic version

Ran `POST http://localhost:8000/ask?question=Hello` in WSL; response was **HTTP 200** with `{"answer":"Agent đang hoạt động tốt! (mock response) Hỏi thêm câu hỏi đi nhé."}`.

### Exercise 1.3 — Develop vs production

| Feature | Develop | Production | Why it matters |
|---|---|---|---|
| Secrets/config | Hard-coded key and database URL | Central settings read from environment | Keeps secrets out of source and supports environment-specific configuration |
| Logging | `print`, including a secret | Structured application logs without secrets | Logs can be searched and do not disclose credentials |
| Binding/port | `localhost:8000` fixed | Configurable host and `PORT`, normally `0.0.0.0` | Allows container and platform traffic to reach the process |
| Health/readiness | Missing | `/health` and `/ready` | Separates process liveness from ability to serve traffic |
| Lifecycle | Development reload | FastAPI lifespan and SIGTERM handling | Supports startup/shutdown hooks and graceful container stop |
| CORS | Unconfigured | Origins loaded from configuration | Restricts browser access to approved origins |

## Part 2 — Docker

### Exercise 2.1 — Basic Dockerfile questions

1. Base image: `python:3.11`.
2. Working directory: `/app`.
3. Copy `requirements.txt` before source so dependency installation stays cached when only application code changes.
4. `CMD` supplies the default process/arguments and can be replaced at container launch. `ENTRYPOINT` defines the executable; supplied arguments are normally appended to it.

### Exercise 2.2 — Build and run

Built and ran `day14-agent:develop`. Image size: **1,667,784,339 bytes (1.67 GB)**. Container `POST /ask?question=What is Docker?` returned **HTTP 200**.

### Exercise 2.3 — Multi-stage build

- Builder stage installs dependencies (and any compilation tools).
- Runtime stage copies only installed packages and the files needed to run the service.
- The final image is smaller because build tools, caches and other builder-only content are left behind; the runtime also uses a slim base and a non-root user.
- Image size: **239,811,296 bytes (240 MB)**. Compared with develop, this is an **85.62%** reduction.

### Exercise 2.4 — Compose architecture

```text
Client → Nginx :80 → Agent :8000
                     ├── Redis :6379 (session/cache/rate-limit)
                     └── Qdrant :6333 (vector data)
```

Compose declares agent, Redis, Qdrant and Nginx. Agent uses the internal network to reach Redis and Qdrant; Nginx is the public entry point and proxies to the agent. Health checks gate dependencies. All four services started; Redis and Qdrant became healthy. Through Nginx, `/health` and `/ask` both returned **HTTP 200**. The stack was then stopped with its project-scoped `down` command.

## Part 3 — Cloud Deployment

### Exercise 3.1/3.2 — Railway or Render

- The final agent in `06-lab-complete/` is deployed on Render at https://k5-l3b-day14-nguyenhuumanh-2a202604015.onrender.com.
- A Render Key Value instance supplies Redis through the Web Service's private `REDIS_URL`; the service reports `environment=production`.
- Public checks on 2026-11-26: `GET /health` returned **200**, `GET /ready` returned **200** with `{"ready":true}`, and `POST /ask` without an API key returned **401**. The responses are saved in `reports/render_smoke.json`. The account owner also ran `POST /ask` with the configured API key in the public `/docs` UI; the screenshot showed **200** and a JSON `answer`. The secret was not shared.

Railway and Render both build the Dockerfile and use `/health` for liveness, but their config files express different platform behavior. `railway.toml` declares a Dockerfile builder plus deploy health-check timeout and retry policy; secrets and Redis are supplied separately in Railway settings. `render.yaml` declares a Web Service with the repository subdirectory as `rootDir`, the Dockerfile path, and the environment variables. Render can generate `AGENT_API_KEY` during Blueprint creation, while `REDIS_URL` uses `sync: false` so it is supplied privately in the dashboard. These differences reflect Railway's build/deploy sections versus Render's service-and-environment Blueprint model.

### Exercise 3.3 — Cloud Run pipeline

`cloudbuild.yaml` describes a build/deploy pipeline: build a container image, publish it to the configured registry, then deploy that image as a Cloud Run service. `service.yaml` describes the service deployment settings, including container/runtime configuration, scaling and environment. Cloud Run injects the listening port; secrets should be supplied through platform secret configuration rather than committed values.

## Part 4 — API Security

### Exercises 4.1–4.3

- Develop API-key auth reads `AGENT_API_KEY` and checks `X-API-Key`; in that sample, a missing key returns 401 and a wrong key returns 403. Rotate by replacing the environment value and restarting/redeploying the service.
- Production JWT flow is `POST /auth/token` → bearer token → protected `/ask`. For the K5 instructions, use `student` / `demo123` at `/auth/token`; do not paste the token into submitted evidence.
- Rate limiter uses a sliding window. The example tiers are 10 requests/minute for users and 100/minute for admins; role selection applies the higher admin tier.
- Develop API-key requests returned missing key → **401**, wrong key → **403**, valid key → **200**. Production JWT token exchange and protected `/ask` both succeeded; the student tier returned **200** for 10 requests and **429** for requests 11–13 within the same minute.

### Exercise 4.4 — Cost guard

Estimate usage before the LLM call; track each user’s spending in a monthly Redis key such as `budget:<user_id>:YYYY-MM`. Reject an estimate that would exceed the $10 monthly budget, add actual token cost after the call, and expire the key after the month boundary. Rate limiting controls request volume; cost guard controls cumulative spend, so both are needed.

## Part 5 — Scaling & Reliability

### Exercises 5.1–5.5

- Liveness `/health` answers whether the process is alive. Readiness `/ready` checks dependencies and answers whether the instance should receive traffic; a failed readiness check should remove it from routing rather than restart a healthy process.
- Graceful shutdown handles SIGTERM by stopping new work, allowing in-flight requests to finish, then closing connections. Uvicorn’s built-in signal handling plus its graceful timeout should be preserved.
- In-memory session state is isolated per process and disappears on restart. Redis stores shared session history so any replica can serve the next turn.
- Nginx is the traffic entry point and distributes requests among agent replicas. Redis is shared by all replicas.
- `test_stateless.py` ran against three agent containers behind Nginx. Five turns were served by all three distinct instances; the Redis-backed session history retained all 10 user/assistant messages.

## CP5 — Final Project

Implemented the Part 6 agent in `06-lab-complete/`: environment config, API-key dependency, Redis sliding-window rate limit, Redis daily cost budget, `/health`, Redis-dependent `/ready`, JSON logs, lifespan cleanup, multi-stage non-root Dockerfile, Compose Redis service, `.dockerignore`, `.env.example`, Railway and Render configs.

| Required check | Status |
|---|---|
| Production-readiness checker | Ran in WSL2 with Docker Desktop |
| Full `PASS 12/12` | **PASS 12/12 — 43/43 checks passed** |
| Docker image size / container health / stop | **236 MB**; health returned 200; `docker stop` exited 0 in 0.6 s |

## CP6 — Cloud Deployment

The Render Web Service is live at https://k5-l3b-day14-nguyenhuumanh-2a202604015.onrender.com. Production `/health` and Redis-backed `/ready` both passed with HTTP 200; unauthenticated `/ask` returned 401. The account owner's authenticated `/ask` test returned 200 with an answer. See `DEPLOYMENT.md` for the exact results. Public `/health` and `/ready` screenshots are in the repository; dashboard and authenticated response screenshots still need to be copied from the account owner's browser.

## CP7 — Benchmark Local

- Added HPA and JWT reference material to both develop and production mock knowledge bases for the two dataset questions (`scaling-03`, `security-02`).
- Added `.github/workflows/eval.yml`, which starts the v2 mock agent and fails the job if the golden-dataset accuracy is below 85%.
- Generated reports: `load_v2_c1.json`, `c10`, `c50`, `c100`, `slow_0`, `slow_0.03`, `slow_0.1`, `eval_v1`, `eval_v2`, and `eval_v2_fixed` under `develop/reports/`.
- v2 accuracy was **23/23 (100%)** with no regressions; final quality gate at 100% passed. v1 baseline was 1/23 (4.3%).
- Concurrency 100 and slow-rate 0.1 exceeded the p95 500 ms SLO; other listed load tests passed.

## CP8 — Observability Stack and Submission

The production Compose stack ran locally. Agent, Prometheus, Grafana, Jaeger, Nginx and Locust started; agent containers became healthy, Prometheus scraped three agents (`up=1`), and Locust CSVs were saved under `benchmark-results/`. The final scale comparison used **100 users, 10 users/s ramp, 2 minutes** for both 1 and 3 replicas. With `MOCK_ERROR_RATE=0.20` and `MOCK_SLOW_RATE=0.30`, `AgentHighErrorRate` and `AgentHighLatencyP95` both reached **firing**. Additional fault tests showed `LLMCostBurnRateHigh` firing with `mock-llm-large`, and `AgentInstanceDown` firing after one agent replica was paused; Locust observed 29 HTTP 504s in the latter test. Six observability screenshots are saved under `screenshots/`. The paused replica was restored. The Dockerfile's Python user base was corrected after the first run exposed a missing-uvicorn crash. Cloud deployment and public readiness were verified separately on Render.

## AI assistance log

- Used AI assistance to implement and review the Part 6 Redis-backed production app, Docker/deployment configuration, and evaluation workflow.
- Used AI assistance to inspect local run output, diagnose the observability image's Python user-site configuration, and correct the Dockerfile.
- Validation and benchmark outcomes above are from local commands and generated reports. Cloud health and readiness outcomes are from the public Render service.
