# Command Reference

Complete reference for all ClickHouse Operator CLI commands.

## Global Options

- `--config <path>` - Path to global config file
- `--log-level <level>` - Log level (DEBUG, INFO, WARNING, ERROR)
- `--output-format <format>` - Output format (table, json)
- `--dry-run` - Preview changes without executing

## Setup Management

### Add Setup

```bash
ch-operator setup add <name> --config-file <file>
```

Adds a new setup configuration.

**Options:**
- `--config-file <file>` - Path to setup configuration file (required)

**Example:**
```bash
ch-operator setup add production --config-file config.yaml
```

### List Setups

```bash
ch-operator setup list
```

Lists all configured setups.

**Example:**
```bash
ch-operator setup list
```

### Show Setup

```bash
ch-operator setup show <name>
```

Shows detailed setup configuration.

**Example:**
```bash
ch-operator setup show production
```

## Plan Workflow

### Generate Plan

```bash
ch-operator plan generate <setup> [--operation <type>] [--dry-run]
```

Generates a migration plan from DDL file.

**Options:**
- `--operation <type>` - Operation type (default: schema_migrate)
- `--dry-run` - Preview without generating plan

**Example:**
```bash
ch-operator plan generate production
```

### Validate Plan

```bash
ch-operator plan validate <setup> [--plan-id <id>] [--dry-run]
```

Validates a migration plan.

**Options:**
- `--plan-id <id>` - Plan ID to validate (default: latest)
- `--dry-run` - Preview validation

**Example:**
```bash
ch-operator plan validate production
```

### Show Plan

```bash
ch-operator plan show <setup> [--plan-id <id>]
```

Shows plan details.

**Options:**
- `--plan-id <id>` - Plan ID to show (default: latest)

**Example:**
```bash
ch-operator plan show production
```

## Migration

### Apply Plan

```bash
ch-operator apply <setup> [--plan-id <id>] [--auto-approve] [--dry-run]
```

Applies a migration plan.

**Options:**
- `--plan-id <id>` - Plan ID to apply (default: latest)
- `--auto-approve` - Skip confirmation prompt
- `--dry-run` - Preview changes

**Example:**
```bash
ch-operator apply production --auto-approve
```

### Schema Diff

```bash
ch-operator schema <setup> [--diff] [--dry-run]
```

Shows schema differences between file and live.

**Options:**
- `--diff` - Show differences
- `--dry-run` - Preview

**Example:**
```bash
ch-operator schema production --diff
```

### Rollback

```bash
ch-operator rollback <setup> [--plan-id <id>] [--auto-approve] [--dry-run]
```

Rolls back to a previous schema version.

**Options:**
- `--plan-id <id>` - Plan ID to rollback to
- `--auto-approve` - Skip confirmation
- `--dry-run` - Preview rollback

**Example:**
```bash
ch-operator rollback production --plan-id plan-20240115-120000
```

## Monitoring

### Health Check

```bash
ch-operator health <setup> [--detailed] [--dry-run]
```

Checks cluster health.

**Options:**
- `--detailed` - Show detailed health information
- `--dry-run` - Preview

**Example:**
```bash
ch-operator health production --detailed
```

### Metrics

```bash
ch-operator metrics <setup> [--type <type>] [--format <format>]
```

Shows cluster metrics.

**Options:**
- `--type <type>` - Metric type (query, replication, storage, system)
- `--format <format>` - Output format (table, json, prometheus)

**Example:**
```bash
ch-operator metrics production --type query
```

### Alerts

```bash
ch-operator alerts <setup>
```

Checks for alerts based on thresholds.

**Example:**
```bash
ch-operator alerts production
```

## Backup & Restore

### Create Backup

```bash
ch-operator backup <setup> [--type <type>] [--s3-bucket <bucket>] [--database <db>] [--table <table>] [--dry-run]
```

Creates a backup.

**Options:**
- `--type <type>` - Backup type (full, database, table)
- `--s3-bucket <bucket>` - S3 bucket for backup
- `--database <db>` - Database name (for database backup)
- `--table <table>` - Table name (for table backup)
- `--dry-run` - Preview backup plan

**Example:**
```bash
ch-operator backup production --type full --s3-bucket my-backups
```

### List Backups

```bash
ch-operator backup list <setup>
```

Lists available backups.

**Example:**
```bash
ch-operator backup list production
```

### Restore

```bash
ch-operator restore <setup> --backup-id <id> [--database <db>] [--table <table>] [--auto-approve] [--dry-run]
```

Restores from backup.

**Options:**
- `--backup-id <id>` - Backup ID to restore (required)
- `--database <db>` - Database to restore
- `--table <table>` - Table to restore
- `--auto-approve` - Skip confirmation
- `--dry-run` - Preview restore plan

**Example:**
```bash
ch-operator restore production --backup-id backup-20240115-120000
```

### Verify Backup

```bash
ch-operator backup verify <setup> --backup-id <id> [--s3-bucket <bucket>]
```

Verifies backup integrity.

**Example:**
```bash
ch-operator backup verify production --backup-id backup-20240115-120000
```

## Scaling

### Horizontal Scaling

```bash
ch-operator scale horizontal <setup> [--replicas <n>] [--shards <n>] [--dry-run]
```

Scales cluster horizontally.

**Options:**
- `--replicas <n>` - Number of replicas
- `--shards <n>` - Number of shards
- `--dry-run` - Preview scaling plan

**Example:**
```bash
ch-operator scale horizontal production --replicas 5
```

### Vertical Scaling

```bash
ch-operator scale vertical <setup> [--cpu <cores>] [--memory <size>] [--dry-run]
```

Scales cluster vertically.

**Options:**
- `--cpu <cores>` - CPU cores
- `--memory <size>` - Memory size (e.g., 32Gi)
- `--dry-run` - Preview scaling plan

**Example:**
```bash
ch-operator scale vertical production --cpu 8 --memory 32Gi
```

## Performance

### Analyze

```bash
ch-operator performance analyze <setup> [--slow-queries] [--query <sql>] [--stats]
```

Analyzes query performance.

**Options:**
- `--slow-queries` - Show slow queries
- `--query <sql>` - Analyze specific query
- `--stats` - Show query statistics

**Example:**
```bash
ch-operator performance analyze production --slow-queries
```

### Optimize

```bash
ch-operator performance optimize <setup>
```

Gets optimization recommendations.

**Example:**
```bash
ch-operator performance optimize production
```

## Data Management

### Partition Management

```bash
ch-operator data partitions <setup> [--list] [--cleanup] [--older-than <period>] [--dry-run]
```

Manages table partitions.

**Options:**
- `--list` - List partitions
- `--cleanup` - Clean up old partitions
- `--older-than <period>` - Age threshold (e.g., 90d)
- `--dry-run` - Preview

**Example:**
```bash
ch-operator data partitions production --cleanup --older-than 90d
```

### TTL Management

```bash
ch-operator data ttl <setup> [--list] [--optimize] [--dry-run]
```

Manages TTL policies.

**Options:**
- `--list` - List TTL policies
- `--optimize` - Optimize TTL policies
- `--dry-run` - Preview

**Example:**
```bash
ch-operator data ttl production --optimize
```

## Security

### User Management

```bash
ch-operator security users <setup> [list|create|update|delete] [--user <name>] [--password <pass>]
```

Manages users.

**Example:**
```bash
ch-operator security users production list
```

### Audit Logs

```bash
ch-operator security audit <setup> [--user <name>] [--since <date>] [--type <type>]
```

Views audit logs.

**Options:**
- `--user <name>` - Filter by user
- `--since <date>` - Filter by date
- `--type <type>` - Filter by query type

**Example:**
```bash
ch-operator security audit production --since 2024-01-01
```

## Disaster Recovery

### Replication Status

```bash
ch-operator dr replication <setup>
```

Shows replication status.

**Example:**
```bash
ch-operator dr replication production
```

### Consistency Check

```bash
ch-operator dr consistency <setup>
```

Checks data consistency across replicas.

**Example:**
```bash
ch-operator dr consistency production
```

### Failover

```bash
ch-operator dr failover <setup> [--target-replica <name>] [--auto-approve] [--dry-run]
```

Performs failover to another replica.

**Options:**
- `--target-replica <name>` - Target replica
- `--auto-approve` - Skip confirmation
- `--dry-run` - Preview failover plan

**Example:**
```bash
ch-operator dr failover production --target-replica replica-2
```

## Integration

### GitOps

```bash
ch-operator gitops <setup> [sync|status] [--repo <url>] [--branch <branch>]
```

GitOps integration commands.

**Options:**
- `sync` - Sync schema from Git
- `status` - Show GitOps status
- `--repo <url>` - Git repository URL
- `--branch <branch>` - Git branch

**Example:**
```bash
ch-operator gitops production sync --repo https://github.com/org/schemas
```
