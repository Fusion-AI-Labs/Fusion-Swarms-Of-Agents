-- Add partition_id to agents table
ALTER TABLE agents 
ADD COLUMN IF NOT EXISTS partition_id INT NOT NULL DEFAULT 0;

-- Create index for partition queries
CREATE INDEX IF NOT EXISTS idx_agents_partition ON agents(partition_id);

-- Query log table for affinity analysis
CREATE TABLE IF NOT EXISTS query_log (
    query_id BIGSERIAL PRIMARY KEY,
    query_type TEXT NOT NULL, -- 'agent_list', 'task_search', 'optimization', etc.
    agent_filter TEXT[] NULL, -- agents involved in filter
    result_agent_ids TEXT[] NULL, -- agents returned in results
    
    request_params JSONB NOT NULL DEFAULT '{}'::jsonb,
    result_count INT NOT NULL DEFAULT 0,
    
    partition_id INT NOT NULL DEFAULT 0,
    container_id TEXT NULL, -- which container handled it
    
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Indexes for query log analysis
CREATE INDEX IF NOT EXISTS idx_query_log_created_at ON query_log(created_at);
CREATE INDEX IF NOT EXISTS idx_query_log_type ON query_log(query_type);
CREATE INDEX IF NOT EXISTS idx_query_log_partition ON query_log(partition_id);

-- Agent load metrics table
CREATE TABLE IF NOT EXISTS agent_load_metrics (
    metric_id BIGSERIAL PRIMARY KEY,
    agent_id TEXT NOT NULL REFERENCES agents(agent_id) ON DELETE CASCADE,
    
    -- Load indicators
    tasks_completed_1h INT NOT NULL DEFAULT 0,
    tasks_completed_24h INT NOT NULL DEFAULT 0,
    active_tasks INT NOT NULL DEFAULT 0,
    
    -- Performance metrics
    avg_completion_time_ms INT NULL,
    success_rate_24h FLOAT NULL, -- 0.0 to 1.0
    
    -- Computed load score (0.0 to 1.0, higher = more loaded)
    load_score FLOAT NOT NULL DEFAULT 0.0,
    
    measured_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    partition_id INT NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_agent_load_metrics_agent ON agent_load_metrics(agent_id);
CREATE INDEX IF NOT EXISTS idx_agent_load_metrics_partition ON agent_load_metrics(partition_id);
CREATE INDEX IF NOT EXISTS idx_agent_load_metrics_measured_at ON agent_load_metrics(measured_at);

-- Update partition_id for existing agents (distribute evenly)
-- Agents 1-250 -> partition 0, 251-500 -> partition 1
UPDATE agents 
SET partition_id = CASE 
    WHEN RIGHT(agent_id, 6)::int <= 250 THEN 0 
    ELSE 1 
END
WHERE partition_id = 0;
