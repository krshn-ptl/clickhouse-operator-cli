# Backup and Restore Guide

This guide explains how to backup and restore ClickHouse data using the operator.

## Backup Types

### Full Backup

Backs up all databases and tables:

```bash
ch-operator backup production --type full --s3-bucket my-backups
```

### Database Backup

Backs up a specific database:

```bash
ch-operator backup production --type database --database analytics --s3-bucket my-backups
```

### Table Backup

Backs up a specific table:

```bash
ch-operator backup production --type table --table analytics.events --s3-bucket my-backups
```

## Backup Configuration

### S3 Configuration

The operator uses AWS S3 for backups. Configure AWS credentials:

```bash
export AWS_ACCESS_KEY_ID=your-key
export AWS_SECRET_ACCESS_KEY=your-secret
export AWS_DEFAULT_REGION=us-east-1
```

Or use IAM roles (for Kubernetes).

### Backup Plan

Before creating a backup, the operator generates a backup plan:

```bash
# Generate backup plan (dry-run)
ch-operator backup production --type full --s3-bucket my-backups --dry-run

# Create backup
ch-operator backup production --type full --s3-bucket my-backups
```

## Restore Operations

### Restore from Backup

```bash
# List available backups
ch-operator backup list production

# Restore full backup
ch-operator restore production --backup-id backup-20240115-120000 --s3-bucket my-backups

# Restore specific database
ch-operator restore production --backup-id backup-20240115-120000 --database analytics --s3-bucket my-backups

# Restore specific table
ch-operator restore production --backup-id backup-20240115-120000 --table analytics.events --s3-bucket my-backups
```

### Restore Plan

The operator generates a restore plan before restoring:

```bash
# Generate restore plan (dry-run)
ch-operator restore production --backup-id backup-20240115-120000 --dry-run

# Execute restore
ch-operator restore production --backup-id backup-20240115-120000 --auto-approve
```

## Backup Verification

Verify backup integrity:

```bash
# Verify backup
ch-operator backup verify production --backup-id backup-20240115-120000 --s3-bucket my-backups
```

This checks:
- Backup file integrity
- Metadata consistency
- Table structure matches

## Automated Backups

### Using Cron

Create a cron job for automated backups:

```bash
# Daily full backup at 2 AM
0 2 * * * ch-operator backup production --type full --s3-bucket my-backups
```

### Using Kubernetes CronJob

```yaml
apiVersion: batch/v1
kind: CronJob
metadata:
  name: clickhouse-backup
spec:
  schedule: "0 2 * * *"
  jobTemplate:
    spec:
      template:
        spec:
          containers:
          - name: backup
            image: clickhouse-operator:latest
            command:
            - ch-operator
            - backup
            - production
            - --type
            - full
            - --s3-bucket
            - my-backups
          restartPolicy: OnFailure
```

## Backup Retention

The operator maintains backup metadata. List backups:

```bash
# List all backups
ch-operator backup list production

# Show backup details
ch-operator backup show production --backup-id backup-20240115-120000
```

## Best Practices

1. **Regular Backups**
   - Full backup: Weekly
   - Database backup: Daily
   - Table backup: As needed

2. **Test Restores**
   - Periodically test restore process
   - Verify data integrity after restore

3. **Backup Before Migrations**
   ```bash
   # Always backup before schema changes
   ch-operator backup production --type full
   ch-operator plan generate production
   ch-operator apply production
   ```

4. **Multiple Backup Locations**
   - Use different S3 buckets/regions
   - Keep local copies for critical data

5. **Monitor Backup Size**
   - Large backups take time
   - Plan maintenance windows

## Disaster Recovery

### Full Disaster Recovery

```bash
# 1. Restore full backup
ch-operator restore production --backup-id latest --s3-bucket my-backups --auto-approve

# 2. Verify restore
ch-operator backup verify production --backup-id latest

# 3. Check cluster health
ch-operator health production
```

### Point-in-Time Recovery

For point-in-time recovery, use incremental backups or ClickHouse's native backup features.

