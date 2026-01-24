# Kubernetes Setup Example

This example demonstrates setting up ClickHouse operator for a Kubernetes-managed ClickHouse cluster.

## Configuration File

Create `config-k8s.yaml`:

```yaml
clickhouse:
  host: clickhouse.clickstack.svc.cluster.local
  port: 8123
  user: default
  password: ""
  connection_type: kubernetes_service

kubernetes:
  namespace: clickstack
  configmap_name: clickhouse-ddl-scripts

cluster:
  name: main
  use_on_cluster: true

schema:
  ddl_file: ./schemas/k8s/ddl.sql

settings:
  managed: true

scaling:
  supported: true
  kubernetes_managed: true
```

## DDL File

Create `schemas/k8s/ddl.sql`:

```sql
-- Create databases
CREATE DATABASE IF NOT EXISTS otel_logs ON CLUSTER main;
CREATE DATABASE IF NOT EXISTS analytics ON CLUSTER main;

-- Create ReplicatedMergeTree table
CREATE TABLE IF NOT EXISTS otel_logs.logs_local ON CLUSTER main
(
    `Timestamp` DateTime64(9),
    `ServiceName` LowCardinality(String),
    `LogLevel` LowCardinality(String),
    `Message` String,
    `TraceId` String
)
ENGINE = ReplicatedMergeTree(
    '/clickhouse/tables/{shard}/{database}/{table}',
    '{replica}'
)
PARTITION BY toDate(Timestamp)
ORDER BY (ServiceName, Timestamp)
SETTINGS
    ttl_only_drop_parts = 1,
    storage_policy = 'hot_cold',
    parts_to_delay_insert = 300;

-- Create ReplicatedSummingMergeTree table
CREATE TABLE IF NOT EXISTS analytics.metrics ON CLUSTER main
(
    `timestamp` DateTime,
    `metric_name` String,
    `value` UInt64
)
ENGINE = ReplicatedSummingMergeTree(
    '/clickhouse/tables/{shard}/{database}/{table}',
    '{replica}'
)
PARTITION BY toYYYYMMDD(timestamp)
ORDER BY (timestamp, metric_name)
SETTINGS
    ttl_only_drop_parts = 1;

-- Create materialized view
CREATE MATERIALIZED VIEW IF NOT EXISTS otel_logs.logs_by_service_mv ON CLUSTER main
TO otel_logs.logs_by_service
AS SELECT
    toStartOfMinute(Timestamp) AS minute,
    ServiceName,
    LogLevel,
    count() AS log_count
FROM otel_logs.logs_local
GROUP BY minute, ServiceName, LogLevel;

-- Create users
CREATE USER IF NOT EXISTS ingestion_user ON CLUSTER main
    IDENTIFIED WITH sha256_password BY '{{INGESTION_PASSWORD}}'
    SETTINGS PROFILE ingestion;

CREATE USER IF NOT EXISTS readonly_user ON CLUSTER main
    IDENTIFIED WITH sha256_password BY '{{READONLY_PASSWORD}}'
    SETTINGS PROFILE readonly;

-- Grant permissions
GRANT SELECT, INSERT, CREATE TABLE ON otel_logs.* TO ingestion_user ON CLUSTER main;
GRANT SELECT ON otel_logs.* TO readonly_user ON CLUSTER main;
GRANT SELECT ON analytics.* TO readonly_user ON CLUSTER main;
```

## Usage

```bash
# Add setup
ch-operator setup add k8s-cluster --config-file config-k8s.yaml

# Generate plan with dry-run
ch-operator plan generate k8s-cluster --dry-run

# Validate plan
ch-operator plan validate k8s-cluster

# Show plan details
ch-operator plan show k8s-cluster

# Apply plan
ch-operator apply k8s-cluster --auto-approve

# Check health
ch-operator health k8s-cluster

# Scale horizontally
ch-operator scale horizontal k8s-cluster --replicas 5
```

