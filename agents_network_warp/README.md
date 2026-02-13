# Quantum Optimizer v0.5.0

A quantum-inspired optimization system for the GOD Agents Network, using simulated annealing to solve complex multi-objective optimization problems.

## 🚀 Quick Start

```bash
# Start services
cd agents_network
docker compose up -d

# Test health
curl http://localhost:8081/health

# Run optimization
curl -X POST http://localhost:8081/api/quantum/optimize-tasks \
  -H "Content-Type: application/json" \
  -d '{"max_assignments": 10}'
```

## 📚 Documentation

- **[Complete Documentation](QUANTUM_OPTIMIZER_DOCUMENTATION.md)** - Full technical documentation
- **[API Quick Reference](API_QUICK_REFERENCE.md)** - Quick command reference
- **[Changelog](CHANGELOG.md)** - Version history and changes

## ✨ Key Features

### Core Optimization
- **Simulated Annealing** - Ising model-based optimization
- **Parallel Execution** - 8x parallel instances with Rayon
- **Redis Caching** - 1372x speedup (49s → 36ms)

### Phase 4: Affinity & Rebalancing
- **Query Affinity Analysis** - Minimize cross-partition queries
- **Dynamic Rebalancing** - Smart partition placement
- **Load-Based Placement** - Distribute agents by load score

### Phase 5: Advanced Analytics
- **Multi-Objective Pareto** - Optimize for conflicting objectives
- **Predictive Analytics** - 24-hour workload forecasting
- **Real-Time Streaming** - Live optimization progress
- **History Tracking** - Performance analytics

## 🔧 API Endpoints

### Core
- `POST /api/quantum/optimize-tasks` - Agent-task assignment
- `POST /api/quantum/select-provider` - LLM provider selection
- `POST /api/quantum/rebalance-partition` - Partition optimization

### Phase 5
- `POST /api/quantum/pareto-optimize` - Multi-objective optimization
- `GET /api/quantum/predict-workload` - Workload prediction
- `GET /api/quantum/forecast` - 24-hour forecast
- `GET /api/quantum/history` - Optimization history
- `GET /api/quantum/realtime-metrics` - Real-time metrics

### Monitoring
- `GET /api/quantum/stats` - System status
- `GET /api/quantum/cache-metrics` - Cache performance
- `POST /api/quantum/clear-cache` - Clear cache

## 📊 Performance

| Metric | Value |
|--------|-------|
| Cache Hit Rate | 75%+ |
| Cached Optimization | ~36ms |
| Uncached Optimization | ~12s (parallel) |
| Speedup | 1372x |

## 🏗️ Architecture

```
┌─────────────────────────────────────────┐
│     Quantum Optimizer v0.5.0           │
├─────────────────────────────────────────┤
│  Annealing │ Multi-Obj │ Predictive   │
│  Partition │ Provider  │ Streaming    │
├─────────────────────────────────────────┤
│           Redis Cache                   │
├─────────────────────────────────────────┤
│  Agents │ Tasks │ Query │ Load │ Hist  │
└─────────────────────────────────────────┘
```

## 🛠️ Tech Stack

- **Rust** + Tokio (async runtime)
- **Warp** (web framework)
- **PostgreSQL** (data storage)
- **Redis** (caching)
- **ndarray + rayon** (numerical computing)

## 📦 Deployment

```bash
# Build
docker compose build app-warp

# Deploy
docker compose up -d app-warp

# Scale (multiple partitions)
docker compose up -d --scale app-warp=2
```

## 📝 Environment

```bash
DATABASE_URL=postgres://postgres:postgres@db:5432/fusion_agents
REDIS_URL=redis://redis:6379
PARTITION_ID=1
BIND_ADDR=0.0.0.0:8081
```

## 📈 Background Jobs

| Job | Interval | Description |
|-----|----------|-------------|
| Cache Warming | 5 min | Precompute scenarios |
| Metrics | 60 sec | Cache performance |
| Load Monitor | 2 min | Agent load scores |
| Query Log | 10 min | Affinity tracking |

## 🔬 Algorithm

### Simulated Annealing
```rust
// Energy calculation (Ising model)
E = -0.5 × Σ(W_ij × s_i × s_j)

// Metropolis criterion
P(accept) = exp(-ΔE / T)
```

### Compatibility Scoring
- Capabilities match: 40 pts
- Rank bonus: 5-30 pts
- Reputation: 0-20 pts
- Status bonus: 10 pts

## 📄 License

Copyright 2026 GOD Agents Network. All rights reserved.
