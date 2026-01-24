# Schema Migration Guide

This guide explains how to migrate ClickHouse schemas using the operator.

## Overview

The operator uses a three-step workflow:
1. **Plan**: Generate migration plan from DDL file
2. **Validate**: Validate the plan for safety
3. **Apply**: Execute the migration

## Step 1: Prepare Your DDL File

Create or update your DDL file with the desired schema:

```sql
-- schemas/production/ddl.sql
CREATE DATABASE IF NOT EXISTS analytics ON CLUSTER main;

CREATE TABLE IF NOT EXISTS analytics.events ON CLUSTER main
(
    `id` UUID,
    `timestamp` DateTime,
    `user_id` UInt64,
    `event_type` String
)
ENGINE = ReplicatedMergeTree(...)
PARTITION BY toYYYYMM(timestamp)
ORDER BY (timestamp, user_id);
```

## Step 2: Generate Migration Plan

```bash
ch-operator plan generate production
```

This will:
- Parse your DDL file
- Fetch current live schema from ClickHouse
- Compare schemas
- Generate migration plan with all changes

## Step 3: Review the Plan

```bash
# Show plan details
ch-operator plan show production

# Or validate it
ch-operator plan validate production
```

The plan shows:
- **Added objects**: New databases, tables, views, users
- **Modified objects**: Changed columns, settings, engines
- **Removed objects**: Objects to be dropped
- **Dependencies**: Execution order
- **Risk assessment**: Low/Medium/High risk operations

## Step 4: Apply the Plan

### Dry-Run First

```bash
ch-operator apply production --dry-run
```

This shows what would happen without making changes.

### Apply for Real

```bash
ch-operator apply production --auto-approve
```

Or without auto-approve for interactive confirmation.

## Migration Types

### Additive Changes (Low Risk)

- Creating new databases
- Creating new tables
- Adding columns
- Creating views
- Adding users

### Modifications (Medium Risk)

- Changing column types
- Modifying table settings
- Changing partition keys
- Updating user permissions

### Destructive Changes (High Risk)

- Dropping tables
- Dropping databases
- Removing columns
- Dropping users

## Best Practices

1. **Always use dry-run first**
   ```bash
   ch-operator plan generate production --dry-run
   ch-operator apply production --dry-run
   ```

2. **Review plans carefully**
   ```bash
   ch-operator plan show production
   ```

3. **Backup before destructive changes**
   ```bash
   ch-operator backup production --type full
   ```

4. **Test in staging first**
   - Create a staging setup
   - Test migrations there
   - Then apply to production

5. **Use version control**
   - Keep DDL files in Git
   - Tag versions
   - Use GitOps integration

## Handling Errors

If a migration fails:

1. **Check the error message**
   ```bash
   ch-operator plan show production
   ```

2. **Review plan history**
   ```bash
   # Plans are stored in ~/.ch-operator/plans/
   ```

3. **Rollback if needed**
   ```bash
   ch-operator rollback production --plan-id <previous-plan-id>
   ```

4. **Fix DDL and retry**
   - Update DDL file
   - Generate new plan
   - Apply again

## Advanced: Incremental Migrations

For large schemas, you can make incremental changes:

```bash
# Initial setup
ch-operator apply production --auto-approve

# Later: Add new table
# Edit ddl.sql to add new table
ch-operator plan generate production
ch-operator apply production --auto-approve

# Later: Modify existing table
# Edit ddl.sql to modify table
ch-operator plan generate production
ch-operator apply production --auto-approve
```

The operator only applies changes, not full schema recreation.

