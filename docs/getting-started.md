# Getting Started

Welcome to the ClickHouse Operator CLI! This guide will help you get started with managing your ClickHouse clusters.

## Installation

### Prerequisites

- Python 3.8 or higher
- ClickHouse instance (OSS or Cloud)
- (Optional) Kubernetes cluster for Kubernetes-managed setups

### Install from Source

```bash
# Clone the repository
git clone <repository-url>
cd clickhouse-operator

# Install dependencies
pip install -e .

# Verify installation
ch-operator --help
```

### Install from PyPI (when available)

```bash
pip install clickhouse-operator
```

## Quick Start

### 1. Create a Setup Configuration

Create a configuration file `config.yaml`:

```yaml
clickhouse:
  host: localhost
  port: 8123
  user: default
  password: ""
  connection_type: direct  # or kubernetes_service, remote

cluster:
  name: main
  use_on_cluster: false  # Set to true for OSS clusters

schema:
  ddl_file: ./schemas/my-setup/ddl.sql

settings:
  managed: true  # Operator manages table settings

scaling:
  supported: false  # Set to true for Kubernetes-managed clusters
  kubernetes_managed: false
```

### 2. Create a DDL File

Create `schemas/my-setup/ddl.sql`:

```sql
-- Create database
CREATE DATABASE IF NOT EXISTS analytics;

-- Create table
CREATE TABLE IF NOT EXISTS analytics.events
(
    `id` UUID,
    `timestamp` DateTime,
    `user_id` UInt64,
    `event_type` String
)
ENGINE = MergeTree()
PARTITION BY toYYYYMM(timestamp)
ORDER BY (timestamp, user_id);
```

### 3. Add the Setup

```bash
ch-operator setup add my-setup --config-file config.yaml
```

### 4. Generate a Migration Plan

```bash
ch-operator plan generate my-setup
```

This will:
- Parse your DDL file
- Fetch the current schema from ClickHouse
- Compare and generate a migration plan

### 5. Validate the Plan

```bash
ch-operator plan validate my-setup
```

### 6. Apply the Plan

```bash
# Dry-run first (recommended)
ch-operator apply my-setup --dry-run

# Apply for real
ch-operator apply my-setup --auto-approve
```

## Configuration Options

### Connection Types

#### Direct Connection
```yaml
clickhouse:
  connection_type: direct
  host: localhost
  port: 8123
```

#### Kubernetes Service
```yaml
clickhouse:
  connection_type: kubernetes_service
  host: clickhouse.namespace.svc.cluster.local
  port: 8123
```

#### Remote (ClickHouse Cloud)
```yaml
clickhouse:
  connection_type: remote
  host: your-endpoint.aws.cloud.clickhouse.com
  port: 8443
  secure: true
```

### Cluster Configuration

#### OSS Cluster (with ON CLUSTER)
```yaml
cluster:
  name: main
  use_on_cluster: true
```

#### Single Node / Cloud
```yaml
cluster:
  name: null
  use_on_cluster: false
```

### Settings Management

```yaml
settings:
  managed: true  # Operator manages table settings
```

### Scaling Configuration

```yaml
scaling:
  supported: true  # Enable scaling features
  kubernetes_managed: true  # Kubernetes manages scaling
```

## Common Workflows

### Schema Migration

```bash
# 1. Update DDL file
vim schemas/my-setup/ddl.sql

# 2. Generate plan
ch-operator plan generate my-setup

# 3. Review plan
ch-operator plan show my-setup

# 4. Validate
ch-operator plan validate my-setup

# 5. Apply
ch-operator apply my-setup --auto-approve
```

### Check Schema Differences

```bash
ch-operator schema my-setup --diff
```

### Health Check

```bash
ch-operator health my-setup
```

### Backup

```bash
ch-operator backup my-setup --type full --s3-bucket my-backups
```

## Next Steps

- Read the [Plan Workflow Guide](plan-workflow.md)
- Explore [Examples](examples/)
- Check out [Guides](guides/)
- Review [Command Reference](command-reference.md)

## Getting Help

- Check [Troubleshooting Guide](guides/troubleshooting.md)
- Review logs: `~/.ch-operator/logs/ch-operator.log`
- Enable debug logging: `ch-operator --log-level DEBUG <command>`
