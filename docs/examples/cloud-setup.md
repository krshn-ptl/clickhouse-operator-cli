# ClickHouse Cloud Setup Example

This example demonstrates setting up ClickHouse operator for ClickHouse Cloud.

## Configuration File

Create `config-cloud.yaml`:

```yaml
clickhouse:
  host: your-endpoint.aws.cloud.clickhouse.com
  port: 8443
  user: default
  password: "your-password"
  connection_type: remote
  secure: true

cluster:
  name: null
  use_on_cluster: false

schema:
  ddl_file: ./schemas/cloud/ddl.sql

settings:
  managed: false  # Cloud manages settings

scaling:
  supported: false  # Cloud handles scaling
  kubernetes_managed: false
```

## DDL File

Create `schemas/cloud/ddl.sql`:

```sql
-- Note: No ON CLUSTER for Cloud
-- Create database
CREATE DATABASE IF NOT EXISTS production;

-- Create table
CREATE TABLE IF NOT EXISTS production.events
(
    `id` UUID,
    `timestamp` DateTime,
    `user_id` UInt64,
    `event_type` String,
    `data` String
)
ENGINE = MergeTree()
PARTITION BY toYYYYMM(timestamp)
ORDER BY (timestamp, user_id)
TTL timestamp + INTERVAL 90 DAY;

-- Create view
CREATE VIEW IF NOT EXISTS production.events_daily AS
SELECT
    toDate(timestamp) AS date,
    event_type,
    count() AS count
FROM production.events
GROUP BY date, event_type;

-- Create user
CREATE USER IF NOT EXISTS app_user
    IDENTIFIED WITH sha256_password BY '{{APP_PASSWORD}}';

-- Grant permissions
GRANT SELECT, INSERT ON production.* TO app_user;
```

## Usage

```bash
# Add setup
ch-operator setup add cloud-prod --config-file config-cloud.yaml

# Generate plan
ch-operator plan generate cloud-prod

# Apply with dry-run first
ch-operator apply cloud-prod --dry-run

# Apply plan
ch-operator apply cloud-prod --auto-approve

# Check schema differences
ch-operator schema cloud-prod --diff

# Monitor health
ch-operator health cloud-prod

# View metrics
ch-operator metrics cloud-prod
```

