# Monitoring Guide

This guide explains how to monitor ClickHouse clusters using the operator.

## Health Checks

### Basic Health Check

```bash
ch-operator health production
```

Checks:
- Cluster connectivity
- Replica synchronization
- Disk space
- Node availability

### Detailed Health Check

```bash
ch-operator health production --detailed
```

Shows:
- Individual node status
- Replication lag per replica
- Disk usage per node
- Query queue status

## Metrics Collection

### View Metrics

```bash
# All metrics
ch-operator metrics production

# Query performance
ch-operator metrics production --type query

# Replication metrics
ch-operator metrics production --type replication

# Storage metrics
ch-operator metrics production --type storage
```

### Metrics Types

1. **Query Performance**
   - Query duration
   - Query throughput
   - Slow queries
   - Query errors

2. **Replication Metrics**
   - Replication lag
   - Replica sync status
   - Queue size
   - Failed replications

3. **Storage Metrics**
   - Disk usage
   - Table sizes
   - Part count
   - Merge operations

4. **System Metrics**
   - CPU usage
   - Memory usage
   - Network I/O
   - Thread count

## Alerts

### Check Alerts

```bash
ch-operator alerts production
```

### Alert Types

1. **Health Alerts**
   - Cluster down
   - Replica out of sync
   - Disk space low
   - Node unavailable

2. **Performance Alerts**
   - Slow queries
   - High query queue
   - High CPU usage
   - High memory usage

3. **Replication Alerts**
   - High replication lag
   - Replication failures
   - Queue overflow

### Configure Alert Thresholds

Create alert configuration:

```yaml
# alerts.yaml
alerts:
  disk_space:
    threshold: 80  # Alert if disk > 80% full
    severity: high
  
  replication_lag:
    threshold: 60  # Alert if lag > 60 seconds
    severity: medium
  
  slow_queries:
    threshold: 5  # Alert if > 5 slow queries/min
    severity: low
```

## Performance Analysis

### Query Analysis

```bash
# Analyze slow queries
ch-operator performance analyze production --slow-queries

# Profile specific query
ch-operator performance analyze production --query "SELECT * FROM events"

# View query statistics
ch-operator performance analyze production --stats
```

### Optimization Suggestions

```bash
# Get optimization recommendations
ch-operator performance optimize production

# Recommendations include:
# - Index suggestions
# - Partition recommendations
# - Table settings optimization
```

## Continuous Monitoring

### Set Up Monitoring

1. **Health Checks (Cron)**
   ```bash
   # Every 5 minutes
   */5 * * * * ch-operator health production
   ```

2. **Metrics Collection**
   ```bash
   # Every minute
   * * * * * ch-operator metrics production >> metrics.log
   ```

3. **Alert Monitoring**
   ```bash
   # Every 5 minutes
   */5 * * * * ch-operator alerts production
   ```

### Integration with Monitoring Systems

#### Prometheus

Export metrics in Prometheus format:

```bash
ch-operator metrics production --format prometheus
```

#### Grafana

Use operator metrics in Grafana dashboards.

#### CloudWatch (AWS)

Send metrics to CloudWatch:

```bash
ch-operator metrics production --cloudwatch
```

## Best Practices

1. **Regular Health Checks**
   - Automated checks every 5 minutes
   - Manual checks before/after changes

2. **Monitor Key Metrics**
   - Replication lag
   - Disk space
   - Query performance
   - Error rates

3. **Set Up Alerts**
   - Configure thresholds
   - Set up notifications
   - Review alerts regularly

4. **Performance Baseline**
   - Establish baseline metrics
   - Track changes over time
   - Identify trends

5. **Review Logs**
   - Check operator logs
   - Review ClickHouse logs
   - Monitor error patterns

## Troubleshooting

### High Replication Lag

```bash
# Check replication status
ch-operator dr replication production

# Identify slow replicas
ch-operator metrics production --type replication

# Check network connectivity
ch-operator health production
```

### High Disk Usage

```bash
# Check disk usage
ch-operator metrics production --type storage

# Identify large tables
ch-operator data partitions production --list

# Clean up old partitions
ch-operator data partitions production --cleanup --older-than 90d
```

### Slow Queries

```bash
# Analyze slow queries
ch-operator performance analyze production --slow-queries

# Get optimization suggestions
ch-operator performance optimize production

# Review query patterns
ch-operator metrics production --type query
```

