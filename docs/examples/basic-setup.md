# Basic Setup Example

This example demonstrates setting up a basic ClickHouse operator configuration for a local ClickHouse instance.

## Configuration File

Create `config.yaml`:

```yaml
clickhouse:
  host: localhost
  port: 8123
  user: default
  password: ""
  connection_type: direct

cluster:
  name: main
  use_on_cluster: false

schema:
  ddl_file: ./schemas/basic/ddl.sql

settings:
  managed: true

scaling:
  supported: false
  kubernetes_managed: false
```

## DDL File

Create `schemas/basic/ddl.sql`:

```sql
-- Create database
CREATE DATABASE IF NOT EXISTS analytics;

-- Create table with MergeTree engine
CREATE TABLE IF NOT EXISTS analytics.events
(
    `timestamp` DateTime,
    `user_id` UInt64,
    `event_type` String,
    `properties` String
)
ENGINE = MergeTree()
PARTITION BY toYYYYMM(timestamp)
ORDER BY (timestamp, user_id)
SETTINGS
    index_granularity = 8192;

-- Create user
CREATE USER IF NOT EXISTS analytics_user
    IDENTIFIED WITH sha256_password BY '{{ANALYTICS_PASSWORD}}';

-- Grant permissions
GRANT SELECT, INSERT ON analytics.* TO analytics_user;
```

## Usage

```bash
# Add setup
ch-operator setup add basic --config-file config.yaml

# Generate plan
ch-operator plan generate basic

# Validate plan
ch-operator plan validate basic

# Apply plan
ch-operator apply basic --auto-approve

# Check schema differences
ch-operator schema basic --diff
```

