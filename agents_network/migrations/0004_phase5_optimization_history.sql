-- Optimization history for tracking decisions over time
CREATE TABLE IF NOT EXISTS optimization_history (
    history_id BIGSERIAL PRIMARY KEY,
    optimization_type TEXT NOT NULL, -- 'agent_task', 'partition', 'provider'
    
    -- Input parameters
    input_params JSONB NOT NULL DEFAULT '{}'::jsonb,
    
    -- Results
    result_data JSONB NOT NULL DEFAULT '{}'::jsonb,
    assignments_count INT NOT NULL DEFAULT 0,
    energy_score FLOAT NULL,
    
    -- Performance metrics
    execution_time_ms INT NOT NULL DEFAULT 0,
    cached BOOLEAN NOT NULL DEFAULT false,
    
    -- Partition info
    partition_id INT NOT NULL DEFAULT 0,
    container_id TEXT NULL,
    
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_optimization_history_type ON optimization_history(optimization_type);
CREATE INDEX IF NOT EXISTS idx_optimization_history_partition ON optimization_history(partition_id);
CREATE INDEX IF NOT EXISTS idx_optimization_history_created ON optimization_history(created_at);

-- Workload patterns for predictive optimization
CREATE TABLE IF NOT EXISTS workload_patterns (
    pattern_id BIGSERIAL PRIMARY KEY,
    
    -- Time-based pattern
    hour_of_day INT NOT NULL CHECK (hour_of_day BETWEEN 0 AND 23),
    day_of_week INT NOT NULL CHECK (day_of_week BETWEEN 0 AND 6),
    
    -- Workload characteristics
    avg_agent_queries FLOAT NOT NULL DEFAULT 0,
    avg_task_count FLOAT NOT NULL DEFAULT 0,
    avg_optimization_requests FLOAT NOT NULL DEFAULT 0,
    
    -- Predicted optimal parameters
    recommended_temp FLOAT NOT NULL DEFAULT 1.0,
    recommended_iterations INT NOT NULL DEFAULT 1000,
    recommended_parallelism INT NOT NULL DEFAULT 8,
    
    -- Accuracy tracking
    prediction_accuracy FLOAT NULL, -- 0.0 to 1.0
    samples_count INT NOT NULL DEFAULT 1,
    
    last_updated TIMESTAMPTZ NOT NULL DEFAULT now(),
    
    UNIQUE(hour_of_day, day_of_week)
);

CREATE INDEX IF NOT EXISTS idx_workload_patterns_time ON workload_patterns(hour_of_day, day_of_week);

-- Performance metrics for Prometheus export
CREATE TABLE IF NOT EXISTS optimization_metrics (
    metric_id BIGSERIAL PRIMARY KEY,
    metric_name TEXT NOT NULL,
    metric_value FLOAT NOT NULL,
    metric_labels JSONB NOT NULL DEFAULT '{}'::jsonb,
    partition_id INT NOT NULL DEFAULT 0,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_optimization_metrics_name ON optimization_metrics(metric_name);
CREATE INDEX IF NOT EXISTS idx_optimization_metrics_recorded ON optimization_metrics(recorded_at);

-- Insert default workload patterns (will be updated with real data)
INSERT INTO workload_patterns (hour_of_day, day_of_week, avg_agent_queries, avg_task_count)
SELECT h, d, 0, 0
FROM generate_series(0, 23) AS h,
     generate_series(0, 6) AS d
ON CONFLICT (hour_of_day, day_of_week) DO NOTHING;

