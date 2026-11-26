# Benchmark & Observability Report — Day 14

**Họ tên:** Nguyen Huu Manh  
**Ngày chạy:** 2026-11-26  
**Môi trường:** WSL2 Ubuntu 26.04.1, Python 3.14.4, Docker Desktop 29.9.3. CPU/RAM allocation not recorded.

> Develop load and eval values come from the JSON reports in `06-lab-complete/benchmark-observability/develop/reports/`. Production scale and fault results come from Locust CSVs in `06-lab-complete/benchmark-observability/production/benchmark-results/` and the live Prometheus API.

## 1. SLO của agent

| SLI | SLO | Lý do chọn ngưỡng này |
|---|---|---|
| p95 latency `/ask` | ≤ 500 ms | Starter load-test threshold; keeps tail response time bounded |
| Error rate `/ask` | ≤ 2% | Starter load-test threshold for synthetic traffic |
| Accuracy trên golden dataset | ≥ 100% final gate | Final exercise requires fixing missed keywords without regression |

## 2. Benchmark hiệu năng (develop, `load_test.py`)

### 2.1 Concurrency vs latency (agent v2, 300 requests each)

| Concurrency | RPS | p50 (ms) | p95 (ms) | p99 (ms) | Error rate | SLO |
|---:|---:|---:|---:|---:|---:|---|
| 1 | 4.48 | 188.7 | 221.0 | 1681.7 | 0% | PASS |
| 10 | 36.09 | 191.6 | 227.6 | 1703.5 | 0% | PASS |
| 50 | 109.13 | 198.0 | 236.9 | 1689.9 | 0% | PASS |
| 100 | 74.80 | 344.6 | 2093.0 | 2217.3 | 0% | FAIL (p95) |

RPS rose through concurrency 50, then fell at 100. At high concurrency, queueing and contention increased tail latency, so concurrency did not translate linearly to throughput.

### 2.2 Tail latency (300 requests, concurrency 20)

| `MOCK_SLOW_RATE` | avg (ms) | p95 (ms) | p99 (ms) |
|---:|---:|---:|---:|
| 0 | 191.7 | 216.2 | 237.7 |
| 0.03 (default) | 245.3 | 222.8 | 1706.9 |
| 0.1 | 325.6 | 1687.7 | 1712.5 |

P99 reacts to rare slow requests; at a 10% slow rate, p95 also exceeded 1.6 seconds. Average latency hides the experience of the slowest requests, so it is not enough for an SLO.

## 3. Benchmark chất lượng (develop, `eval/run_eval.py`)

| Chỉ số | Agent v1 | Agent v2 | Agent v2 (sau khi sửa KB) |
|---|---:|---:|---:|
| Accuracy | 4.3% (1/23) | 100% (23/23) | 100% (23/23) |
| Avg tokens / câu | 57.6 | 113.7 | 113.7 |
| Tổng cost (USD) | 0.000411 | 0.000790 | 0.000790 |
| Cost / câu đúng (USD) | 0.00041055 | 0.00003436 | 0.00003436 |
| Quality gate | FAIL | PASS (80%, no regression) | PASS (100%, no regression) |

Initial v2 errors and fixes:

| ID | Keyword bị thiếu | Sửa trong knowledge base |
|---|---|---|
| `scaling-03` | `cpu`, `memory`, `custom metrics` | Added HPA documentation covering CPU, memory and custom metrics |
| `security-02` | `token`, `hết hạn`, `chữ ký` | Added JWT/API-key comparison covering token expiry and signature |

v2 used almost twice as many tokens and added 27.3 ms to p95 versus v1, while accuracy rose from 4.3% to 100%. Cost per correct answer fell by about 12×. The KB additions preserved 100% accuracy with no regression.

The quality-gate workflow is `.github/workflows/eval.yml`; it runs v2 against the golden dataset and fails below 85% accuracy.

## 4. Observability stack (production)

### 4.1 Evidence

- [x] Grafana dashboard screenshot: `screenshots/grafana-dashboard.png`.
- [x] Jaeger slow trace search (>1 s): `screenshots/jaeger-slow-trace.png`.
- [x] Jaeger slow trace detail (LLM span 1,689 ms): `screenshots/jaeger-slow-trace-detail.png`.
- [x] Jaeger error traces (`error=true`): `screenshots/jaeger-error-trace.png`.
- [x] Jaeger error trace detail (HTTP 503 and failed LLM span): `screenshots/jaeger-error-trace-detail.png`.
- [x] Prometheus screenshot with `AgentHighErrorRate` and `AgentHighLatencyP95` firing: `screenshots/prometheus-alert-firing.png`.
- [x] Prometheus screenshot with `LLMCostBurnRateHigh` firing: `screenshots/prometheus-cost-alert-firing.png`.
- [x] Prometheus screenshot with `AgentInstanceDown` firing: `screenshots/prometheus-instance-down-firing.png`.
- [x] Prometheus scraped all three agent replicas (`up=1`).

### 4.2 Fault experiments

| # | Change | Alert firing | Time to firing | Clearest panel |
|---|---|---|---|---|
| A | `MOCK_ERROR_RATE=0.20` | `AgentHighErrorRate` firing | Within the 2-minute run | Error rate / request count |
| B | `MOCK_SLOW_RATE=0.30` | `AgentHighLatencyP95` firing (together with the error alert) | Within the 2-minute run | p95 latency |
| C | `LLM_MODEL=mock-llm-large` | `LLMCostBurnRateHigh` firing | Observed within 2m 32s of load start; rule pending at 10:40:07 UTC | Cost burn rate; ~43.8 USD/hour at capture |
| D | Pause `day14-obs-agent-1` | `AgentInstanceDown` firing | Observed within 1m 11s of pause; rule pending at 10:43:17 UTC | Agent instances up; Locust recorded 29 HTTP 504s |
| E | `AGENT_VERSION=v1` | None expected; quality regression needs eval | n/a | Quality evaluation |

Experiment C used 80 users for 3 minutes. Locust recorded 7,449 `/ask` requests with 69 expected mock 503s, and p95 rose to 1,100 ms. Its CSVs are under `06-lab-complete/benchmark-observability/production/benchmark-results/model_large_*`; the alert snapshot is `reports/model_large_alert.json`. Experiment D used 30 users for 55 seconds; 669 `/ask` requests had 29 gateway timeouts and 3 mock 503s. Its CSVs are `instance_paused_*`, and the alert snapshot is `reports/instance_paused_alert.json`. The paused container was unpaused afterward. Reported detection times are bounded by polling intervals rather than exact transition timestamps.

Experiment E is a semantic quality failure; detect it with golden-dataset evaluation and a canary comparison, since service latency and availability can remain healthy. The v1 baseline scored 1/23 on the golden dataset versus v2's 23/23.

### 4.3 Trace investigation

- Slow trace ID: `4505f5034066da84e1c80b4ac7e7b014`. Jaeger measured the `POST /ask` root span at **1,710.532 ms**. The longest operation span was `chat mock-llm-small` at **1,689.155 ms**, or **98.75%** of the root span; `agent.retrieve_context` took 18.350 ms. The detail screenshot is `screenshots/jaeger-slow-trace-detail.png`, and the raw trace is `reports/jaeger_slow_trace.json`.
- The matching JSON log (`reports/jaeger_slow_log.jsonl`) has the same `trace_id` and reports `llm_ms=1689.0` and request latency `ms=1709.8`:

```json
{"ts": "2026-11-26T11:45:06.535536+00:00", "level": "INFO", "service": "observable-agent", "instance": "d15b40669e82", "event": "llm_call", "trace_id": "4505f5034066da84e1c80b4ac7e7b014", "span_id": "2e3de898fc79f6de", "request_id": "0b9e06ab8052", "model": "mock-llm-small", "agent_version": "v2", "input_tokens": 79, "output_tokens": 46, "cost_usd": 3.9e-05, "llm_ms": 1689.0}
```

- Error trace ID: `b8391e4a2339f1f2635442d4855f6a12`. The Jaeger detail screenshot shows HTTP **503** and error marks on the `chat mock-llm-small` span. The raw trace in `reports/jaeger_error_trace.json` records an `exception` event with type `utils.mock_llm.LLMError` and message `Upstream LLM error: 503 Service Unavailable (mock)`; `reports/jaeger_error_log.jsonl` contains the matching `llm_error` and HTTP 503 logs.

## 5. Benchmark scaling (production, Locust headless, 100 users, 2 minutes)

| Agent instances | RPS | p50 (ms) | p95 (ms) | p99 (ms) | Failures |
|---:|---:|---:|---:|---:|---:|
| 1 | 65.19 | 190 | 390 | 1700 | 76 / 7769 (0.98%) |
| 3 | 65.39 | 190 | 450 | 1700 | 63 / 7818 (0.81%) |

Both runs used the same `-u 100 -r 10 -t 2m` settings and waited for healthy agent containers before starting. Locust used `--no-deps` so Compose retained exactly 1 or 3 replicas. The default simulated slow-request (3%) and error (1%) rates explain the 503s and long p99 outliers. Three replicas did not materially increase throughput in this local run, and p95 was higher by 60 ms; the shared Docker host is a possible contributing factor, but this experiment does not isolate the cause. CSV evidence is stored in both `benchmark-results/` and `06-lab-complete/benchmark-observability/production/benchmark-results/`.

## 6. Kết luận

1. Compare p95/p99, not only the average; rare slow requests can dominate user experience.
2. More concurrency can reduce throughput when the service saturates.
3. HTTP health metrics do not measure answer quality; eval gates catch semantic regressions.

For production, I would add a quality-eval regression alert, external synthetic checks at the load-balancer boundary, and per-tenant budget and error metrics with bounded-cardinality labels. CP6 is deployed on Render; public health and Redis readiness checks passed, as recorded in `DEPLOYMENT.md`.
