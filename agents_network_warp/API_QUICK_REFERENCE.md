# Quantum Optimizer API Quick Reference

## Base URL
```
http://localhost:8081
```

## All Endpoints

### Core Optimization

#### Optimize Tasks
```bash
curl -X POST http://localhost:8081/api/quantum/optimize-tasks \
  -H "Content-Type: application/json" \
  -d '{
    "max_assignments": 20,
    "skip_cache": false
  }'
```

#### Select Provider
```bash
curl -X POST http://localhost:8081/api/quantum/select-provider \
  -H "Content-Type: application/json" \
  -d '{
    "providers": [
      {"name": "groq", "avg_latency_ms": 50, "cost_per_1k_tokens": 0.001, "success_rate": 0.95},
      {"name": "anthropic", "avg_latency_ms": 200, "cost_per_1k_tokens": 0.008, "success_rate": 0.98}
    ],
    "request_complexity": 0.8,
    "urgency": 0.9
  }'
```

#### Rebalance Partition
```bash
curl -X POST http://localhost:8081/api/quantum/rebalance-partition \
  -H "Content-Type: application/json" \
  -d '{"dry_run": true}'
```

### Phase 5: Advanced Features

#### Pareto Optimization
```bash
curl -X POST http://localhost:8081/api/quantum/pareto-optimize \
  -H "Content-Type: application/json" \
  -d '{
    "max_assignments": 10,
    "objectives": ["compatibility", "cost", "latency"],
    "weights": [0.5, 0.3, 0.2]
  }'
```

#### Predict Workload
```bash
curl http://localhost:8081/api/quantum/predict-workload
```

#### 24-Hour Forecast
```bash
curl http://localhost:8081/api/quantum/forecast
```

#### Optimization History
```bash
curl http://localhost:8081/api/quantum/history
```

#### Real-time Metrics
```bash
curl http://localhost:8081/api/quantum/realtime-metrics
```

### Monitoring & Management

#### System Stats
```bash
curl http://localhost:8081/api/quantum/stats
```

#### Cache Metrics
```bash
curl http://localhost:8081/api/quantum/cache-metrics
```

#### Clear Cache
```bash
curl -X POST http://localhost:8081/api/quantum/clear-cache
```

#### Health Check
```bash
curl http://localhost:8081/health
```

---

## Response Codes

| Code | Meaning |
|------|---------|
| 200 | Success |
| 404 | Endpoint not found |
| 500 | Internal server error |

---

## Common Parameters

### Optimize Tasks
- `max_assignments`: Number of top assignments to return (default: 20)
- `skip_cache`: Force recompute even if cached (default: false)

### Select Provider
- `providers`: Array of provider configs
- `request_complexity`: 0.0 to 1.0 (higher = more complex)
- `urgency`: 0.0 to 1.0 (higher = more urgent)

### Pareto Optimize
- `objectives`: ["compatibility", "cost", "latency"]
- `weights`: Must sum to 1.0

---

## Quick Test Script

```bash
#!/bin/bash
set -e

BASE="http://localhost:8081"

echo "1. Health Check"
curl -s $BASE/health | jq .

echo -e "\n2. Optimize Tasks"
curl -s -X POST $BASE/api/quantum/optimize-tasks \
  -H "Content-Type: application/json" \
  -d '{"max_assignments":5}' | jq '.assignments_made, .optimization_time_ms'

echo -e "\n3. Cache Metrics"
curl -s $BASE/api/quantum/cache-metrics | jq '.hit_rate_percentage'

echo -e "\n4. Predict Workload"
curl -s $BASE/api/quantum/predict-workload | jq '.confidence, .recommended_params.temperature'

echo -e "\n5. Real-time Metrics"
curl -s $BASE/api/quantum/realtime-metrics | jq '.agents_managed, .cache.hit_rate'

echo -e "\n✅ All tests passed!"
```
