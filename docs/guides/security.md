# Security Guide

This guide explains how to manage ClickHouse security using the operator.

## User Management

### Create Users

Users are defined in DDL files:

```sql
CREATE USER IF NOT EXISTS app_user ON CLUSTER main
    IDENTIFIED WITH sha256_password BY '{{APP_PASSWORD}}'
    SETTINGS PROFILE app_profile;
```

### Manage Users via CLI

```bash
# List users
ch-operator security users list production

# Create user (from DDL)
ch-operator apply production  # Applies user from DDL

# Update user password
ch-operator security users update production --user app_user --password new-password
```

### User Profiles

Define profiles in DDL:

```sql
CREATE SETTINGS PROFILE IF NOT EXISTS app_profile ON CLUSTER main
    SET max_memory_usage = 10000000000
    SET max_query_size = 1000000;
```

## Grant Management

### Grant Permissions

Grants are defined in DDL files:

```sql
-- Database-level grants
GRANT SELECT, INSERT ON analytics.* TO app_user ON CLUSTER main;

-- Table-level grants
GRANT SELECT, INSERT, DELETE ON analytics.events TO app_user ON CLUSTER main;

-- System grants
GRANT SELECT ON system.* TO readonly_user ON CLUSTER main;
```

### Manage Grants via CLI

```bash
# List grants for user
ch-operator security users grants production --user app_user

# Grants are managed through DDL files
# Update DDL and apply:
ch-operator plan generate production
ch-operator apply production
```

## Password Management

### Password Templates

Use password templates in DDL:

```sql
CREATE USER IF NOT EXISTS app_user
    IDENTIFIED WITH sha256_password BY '{{APP_PASSWORD}}';
```

### Provide Passwords

```bash
# Via environment variables
export APP_PASSWORD=secret123
ch-operator apply production

# Via password map file
# passwords.yaml:
#   APP_PASSWORD: secret123
ch-operator apply production --password-file passwords.yaml

# Via CLI (interactive)
ch-operator apply production  # Prompts for passwords
```

### Password Security

- Never commit passwords to Git
- Use password managers
- Rotate passwords regularly
- Use strong passwords

## Audit Logging

### View Audit Logs

```bash
# View recent audit logs
ch-operator security audit production

# Filter by user
ch-operator security audit production --user app_user

# Filter by date
ch-operator security audit production --since 2024-01-01

# Filter by query type
ch-operator security audit production --type SELECT
```

### Audit Log Configuration

Configure audit logging in ClickHouse config:

```xml
<audit_log>
    <database>system</database>
    <table>query_log</table>
    <flush_interval_milliseconds>7500</flush_interval_milliseconds>
</audit_log>
```

## Network Security

### Secure Connections

For remote connections, use HTTPS:

```yaml
clickhouse:
  host: clickhouse.example.com
  port: 8443
  secure: true
  connection_type: remote
```

### Kubernetes Network Policies

Restrict network access:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: clickhouse-operator
spec:
  podSelector:
    matchLabels:
      app: clickhouse-operator
  policyTypes:
  - Ingress
  - Egress
  ingress:
  - from:
    - podSelector:
        matchLabels:
          app: clickhouse
```

## Best Practices

1. **Principle of Least Privilege**
   - Grant minimum required permissions
   - Use separate users for different apps
   - Avoid using default user

2. **Regular Audits**
   ```bash
   # Review user permissions
   ch-operator security users list production
   
   # Review audit logs
   ch-operator security audit production
   ```

3. **Password Management**
   - Use password templates
   - Store passwords securely
   - Rotate regularly

4. **Network Security**
   - Use secure connections
   - Restrict network access
   - Use VPN for remote access

5. **Monitor Access**
   - Review audit logs regularly
   - Set up alerts for suspicious activity
   - Track user activity

## Troubleshooting

### Permission Denied

```bash
# Check user grants
ch-operator security users grants production --user app_user

# Verify DDL grants
ch-operator schema production --diff

# Update grants in DDL and apply
ch-operator apply production
```

### Authentication Failures

```bash
# Verify user exists
ch-operator security users list production

# Check password
# Update password in DDL or via CLI
ch-operator security users update production --user app_user --password new-password
```

### Audit Log Issues

```bash
# Check audit log configuration
# Verify ClickHouse config

# View audit logs
ch-operator security audit production
```

