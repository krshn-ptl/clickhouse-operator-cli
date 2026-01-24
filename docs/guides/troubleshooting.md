# Troubleshooting Guide

This guide helps you troubleshoot common issues with the ClickHouse operator.

## Common Issues

### Connection Issues

#### Cannot Connect to ClickHouse

```bash
# Check connection
ch-operator health production

# Verify configuration
ch-operator setup list
ch-operator setup show production
```

**Solutions:**
- Verify host and port
- Check network connectivity
- Verify credentials
- Check firewall rules

#### Kubernetes Service Connection

```bash
# Verify service exists
kubectl get svc -n clickstack

# Check service endpoints
kubectl get endpoints -n clickstack

# Test connectivity from pod
kubectl exec -it <pod> -- curl http://clickhouse:8123
```

### Schema Migration Issues

#### Plan Generation Fails

```bash
# Check DDL file syntax
ch-operator schema production --diff

# Verify DDL file exists
ls -la schemas/production/ddl.sql

# Check parser errors
ch-operator plan generate production --verbose
```

**Solutions:**
- Fix DDL syntax errors
- Verify file path in config
- Check parser logs

#### Plan Validation Fails

```bash
# View validation errors
ch-operator plan validate production

# Check permissions
ch-operator security users grants production

# Verify cluster state
ch-operator health production
```

**Solutions:**
- Fix SQL syntax errors
- Grant required permissions
- Resolve dependency issues

#### Plan Application Fails

```bash
# Check execution logs
ch-operator plan show production

# View error details
# Check ~/.ch-operator/logs/

# Rollback if needed
ch-operator rollback production --plan-id <previous-plan>
```

**Solutions:**
- Fix SQL errors
- Resolve conflicts
- Check cluster state
- Rollback and retry

### Replication Issues

#### Replication Lag

```bash
# Check replication status
ch-operator dr replication production

# Monitor lag
ch-operator metrics production --type replication

# Check consistency
ch-operator dr consistency production
```

**Solutions:**
- Wait for replication to catch up
- Check network connectivity
- Verify replica health
- Restart lagging replicas

#### Replica Out of Sync

```bash
# Check replica status
ch-operator health production --detailed

# Verify data consistency
ch-operator dr consistency production

# Re-sync if needed
# (May require manual intervention)
```

### Performance Issues

#### Slow Queries

```bash
# Analyze slow queries
ch-operator performance analyze production --slow-queries

# Get optimization suggestions
ch-operator performance optimize production

# Check metrics
ch-operator metrics production --type query
```

**Solutions:**
- Add indexes
- Optimize queries
- Adjust table settings
- Scale resources

#### High Memory Usage

```bash
# Check memory metrics
ch-operator metrics production --type system

# Analyze memory usage
ch-operator performance analyze production --memory
```

**Solutions:**
- Increase memory limits
- Optimize queries
- Adjust table settings
- Scale vertically

### Backup/Restore Issues

#### Backup Fails

```bash
# Check S3 connectivity
aws s3 ls s3://my-backups

# Verify credentials
echo $AWS_ACCESS_KEY_ID

# Check backup plan
ch-operator backup production --type full --dry-run
```

**Solutions:**
- Verify S3 credentials
- Check network connectivity
- Verify bucket permissions
- Check disk space

#### Restore Fails

```bash
# Verify backup exists
ch-operator backup list production

# Check backup integrity
ch-operator backup verify production --backup-id <id>

# Verify restore plan
ch-operator restore production --backup-id <id> --dry-run
```

**Solutions:**
- Verify backup integrity
- Check disk space
- Verify permissions
- Check cluster state

### Scaling Issues

#### Horizontal Scaling Fails

```bash
# Check Kubernetes resources
kubectl get nodes
kubectl describe node <node>

# Verify permissions
kubectl auth can-i create pods -n clickstack

# Check cluster state
ch-operator health production
```

**Solutions:**
- Verify Kubernetes resources
- Check permissions
- Verify cluster health
- Check operator logs

#### Settings Not Updated

```bash
# Check settings
ch-operator schema production --diff

# Verify settings.managed
ch-operator setup show production

# Force settings update
ch-operator schema settings production --update
```

## Debugging

### Enable Verbose Logging

```bash
# Set log level
ch-operator --log-level DEBUG plan generate production

# View logs
tail -f ~/.ch-operator/logs/ch-operator.log
```

### Check Operator Logs

```bash
# View recent logs
tail -n 100 ~/.ch-operator/logs/ch-operator.log

# Search for errors
grep ERROR ~/.ch-operator/logs/ch-operator.log

# View dry-run logs
ch-operator apply production --dry-run --log-level DEBUG
```

### Check ClickHouse Logs

```bash
# Kubernetes
kubectl logs -n clickstack <clickhouse-pod>

# Direct connection
# Check ClickHouse server logs
```

### Plan Debugging

```bash
# Show plan details
ch-operator plan show production --plan-id <id>

# Validate plan
ch-operator plan validate production --plan-id <id>

# Check plan history
ls -la ~/.ch-operator/plans/production/
```

## Getting Help

### Collect Debug Information

```bash
# Health check
ch-operator health production > health.txt

# Metrics
ch-operator metrics production > metrics.txt

# Configuration
ch-operator setup show production > config.txt

# Recent plans
ch-operator plan show production > plan.txt
```

### Report Issues

Include:
- Operator version
- ClickHouse version
- Configuration (sanitized)
- Error messages
- Logs
- Steps to reproduce

## Prevention

### Best Practices

1. **Always use dry-run first**
   ```bash
   ch-operator apply production --dry-run
   ```

2. **Backup before changes**
   ```bash
   ch-operator backup production --type full
   ```

3. **Test in staging**
   - Use staging environment
   - Test migrations there first

4. **Monitor regularly**
   ```bash
   ch-operator health production
   ch-operator metrics production
   ```

5. **Review plans carefully**
   ```bash
   ch-operator plan show production
   ```

6. **Keep DDL in version control**
   - Use Git
   - Tag versions
   - Review changes

