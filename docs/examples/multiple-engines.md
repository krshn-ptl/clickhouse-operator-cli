# Multiple Engine Types Example

This example demonstrates using different table engines in a single setup.

## DDL File

```sql
-- Create database
CREATE DATABASE IF NOT EXISTS multi_engine ON CLUSTER main;

-- ReplicatedMergeTree for main data
CREATE TABLE IF NOT EXISTS multi_engine.events ON CLUSTER main
(
    `id` UUID,
    `timestamp` DateTime,
    `user_id` UInt64,
    `action` String
)
ENGINE = ReplicatedMergeTree(
    '/clickhouse/tables/{shard}/{database}/{table}',
    '{replica}'
)
PARTITION BY toYYYYMM(timestamp)
ORDER BY (timestamp, user_id);

-- ReplicatedSummingMergeTree for aggregated metrics
CREATE TABLE IF NOT EXISTS multi_engine.user_metrics ON CLUSTER main
(
    `date` Date,
    `user_id` UInt64,
    `action_count` UInt64,
    `total_value` UInt64
)
ENGINE = ReplicatedSummingMergeTree(
    '/clickhouse/tables/{shard}/{database}/{table}',
    '{replica}'
)
PARTITION BY toYYYYMM(date)
ORDER BY (date, user_id);

-- ReplicatedReplacingMergeTree for latest state
CREATE TABLE IF NOT EXISTS multi_engine.user_state ON CLUSTER main
(
    `user_id` UInt64,
    `status` String,
    `last_seen` DateTime,
    `updated_at` DateTime
)
ENGINE = ReplicatedReplacingMergeTree(
    '/clickhouse/tables/{shard}/{database}/{table}',
    '{replica}',
    updated_at
)
PARTITION BY toYYYYMM(last_seen)
ORDER BY (user_id);

-- ReplicatedAggregatingMergeTree for pre-aggregated data
CREATE TABLE IF NOT EXISTS multi_engine.aggregated_stats ON CLUSTER main
(
    `date` Date,
    `metric_name` String,
    `value` AggregateFunction(sum, UInt64),
    `count` AggregateFunction(count, UInt64)
)
ENGINE = ReplicatedAggregatingMergeTree(
    '/clickhouse/tables/{shard}/{database}/{table}',
    '{replica}'
)
PARTITION BY toYYYYMM(date)
ORDER BY (date, metric_name);

-- Materialized view to populate SummingMergeTree
CREATE MATERIALIZED VIEW IF NOT EXISTS multi_engine.events_to_metrics_mv ON CLUSTER main
TO multi_engine.user_metrics
AS SELECT
    toDate(timestamp) AS date,
    user_id,
    count() AS action_count,
    sum(1) AS total_value
FROM multi_engine.events
GROUP BY date, user_id;
```

## Usage

The operator automatically handles all engine types:

```bash
# Generate plan - operator detects all engines
ch-operator plan generate multi-engine-setup

# Plan will show:
# - ReplicatedMergeTree: 1 table
# - ReplicatedSummingMergeTree: 1 table
# - ReplicatedReplacingMergeTree: 1 table
# - ReplicatedAggregatingMergeTree: 1 table

# Apply plan
ch-operator apply multi-engine-setup --auto-approve
```

