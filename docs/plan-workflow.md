# Plan Workflow

The ClickHouse Operator CLI uses a Terraform-like plan workflow for safe schema migrations.

## Overview

The plan workflow consists of three steps:

1. **Plan**: Generate a migration plan from your DDL file
2. **Validate**: Validate the plan for safety and correctness
3. **Apply**: Execute the plan to update your ClickHouse cluster

## Why Use Plans?

- **Safety**: Review changes before applying
- **Predictability**: Know exactly what will happen
- **Rollback**: Plans are saved for easy rollback
- **Audit**: Track all schema changes
- **Dry-run**: Test without making changes

## Step 1: Generate Plan

### Basic Usage

```bash
ch-operator plan generate <setup>
```

This command:
1. Parses your DDL file
2. Fetches the current live schema from ClickHouse
3. Compares schemas to detect differences
4. Generates a migration plan with all changes
5. Saves the plan for later use

### Plan Contents

A plan includes:

- **Steps**: Ordered list of migration operations
- **Dependencies**: Execution order (databases → tables → views → users → grants)
- **Risk Assessment**: Low/Medium/High risk for each step
- **Summary**: Count of changes by type
- **Metadata**: Timestamp, setup name, operation type

### Example Plan Output

```json
{
  "plan_id": "plan-20240115-120000-abc123",
  "setup": "production",
  "operation": "schema_migrate",
  "generated_at": "2024-01-15T12:00:00Z",
  "steps": [
    {
      "step_id": 1,
      "operation": "CREATE_DATABASE",
      "target": "analytics",
      "sql": "CREATE DATABASE IF NOT EXISTS analytics ON CLUSTER main",
      "type": "additive",
      "risk_level": "low",
      "dependencies": []
    },
    {
      "step_id": 2,
      "operation": "CREATE_TABLE",
      "target": "analytics.events",
      "sql": "CREATE TABLE ...",
      "type": "additive",
      "risk_level": "low",
      "dependencies": [1]
    }
  ],
  "summary": {
    "databases": {"create": 1, "modify": 0, "drop": 0},
    "tables": {"create": 1, "modify": 0, "drop": 0},
    "total_steps": 2,
    "overall_risk": "low"
  }
}
```

## Step 2: Validate Plan

### Basic Usage

```bash
ch-operator plan validate <setup>
```

This command:
1. Loads the latest plan (or specified plan)
2. Validates SQL syntax
3. Checks dependencies
4. Verifies permissions
5. Checks for potential issues

### Validation Checks

- **SQL Syntax**: Validates all SQL statements
- **Dependencies**: Ensures correct execution order
- **Permissions**: Verifies user has required permissions
- **Conflicts**: Checks for conflicts with existing objects
- **Safety**: Warns about destructive operations

### Validation Output

```bash
Plan validation passed

Warnings:
  - Step 5: Dropping table 'old_table' will delete data

Errors: None
```

## Step 3: Apply Plan

### Basic Usage

```bash
ch-operator apply <setup> --auto-approve
```

This command:
1. Loads the plan
2. Executes steps in dependency order
3. Updates Kubernetes ConfigMap (if configured)
4. Saves schema version
5. Updates plan status

### Interactive Mode

Without `--auto-approve`, the operator prompts for confirmation:

```bash
ch-operator apply production

Plan Summary:
  - Create: 2 databases, 5 tables
  - Modify: 1 table
  - Drop: 0 objects

Risk Level: Low

Apply this plan? [y/N]: y
```

### Dry-Run Mode

Preview changes without executing:

```bash
ch-operator apply production --dry-run
```

This shows what would happen without making changes.

## Plan Management

### List Plans

Plans are automatically saved to `~/.ch-operator/plans/<setup>/`

```bash
# Plans are stored with timestamps
ls ~/.ch-operator/plans/production/
# plan-20240115-120000-abc123.json
# plan-20240114-150000-def456.json
```

### Show Plan

```bash
ch-operator plan show <setup> [--plan-id <id>]
```

Shows detailed plan information.

### Plan History

All plans are saved with:
- Plan ID
- Generation timestamp
- Execution status
- Execution result

## Best Practices

### 1. Always Use Dry-Run First

```bash
# Generate plan with dry-run
ch-operator plan generate production --dry-run

# Apply with dry-run
ch-operator apply production --dry-run
```

### 2. Review Plans Carefully

```bash
# Show plan details
ch-operator plan show production

# Check for high-risk operations
ch-operator plan validate production
```

### 3. Backup Before Applying

```bash
# Create backup
ch-operator backup production --type full

# Then apply
ch-operator apply production --auto-approve
```

### 4. Test in Staging First

```bash
# Test in staging
ch-operator apply staging --auto-approve

# Then apply to production
ch-operator apply production --auto-approve
```

### 5. Keep Plans for Rollback

Plans are automatically saved. Use them for rollback:

```bash
# Rollback to previous plan
ch-operator rollback production --plan-id <previous-plan-id>
```

## Plan Workflow Examples

### Example 1: Adding a New Table

```bash
# 1. Update DDL file (add new table)
vim schemas/production/ddl.sql

# 2. Generate plan
ch-operator plan generate production

# 3. Review plan
ch-operator plan show production

# 4. Validate
ch-operator plan validate production

# 5. Apply
ch-operator apply production --auto-approve
```

### Example 2: Modifying Existing Table

```bash
# 1. Update DDL file (modify table)
vim schemas/production/ddl.sql

# 2. Generate plan
ch-operator plan generate production

# 3. Review changes (especially modifications)
ch-operator plan show production

# 4. Validate (important for modifications)
ch-operator plan validate production

# 5. Apply with dry-run first
ch-operator apply production --dry-run

# 6. Apply for real
ch-operator apply production --auto-approve
```

### Example 3: Destructive Changes

```bash
# 1. Backup first!
ch-operator backup production --type full

# 2. Update DDL file (drop table)
vim schemas/production/ddl.sql

# 3. Generate plan
ch-operator plan generate production

# 4. Review carefully (destructive operations)
ch-operator plan show production

# 5. Validate
ch-operator plan validate production

# 6. Dry-run
ch-operator apply production --dry-run

# 7. Apply (with extra caution)
ch-operator apply production  # Interactive confirmation
```

## Troubleshooting

### Plan Generation Fails

```bash
# Check DDL file syntax
ch-operator schema production --diff

# Verify connection
ch-operator health production
```

### Validation Fails

```bash
# Check validation errors
ch-operator plan validate production

# Fix issues in DDL file
vim schemas/production/ddl.sql

# Regenerate plan
ch-operator plan generate production
```

### Application Fails

```bash
# Check plan status
ch-operator plan show production

# Review logs
tail -f ~/.ch-operator/logs/ch-operator.log

# Rollback if needed
ch-operator rollback production --plan-id <previous-plan>
```

## Advanced: Custom Operations

### Specific Operation Type

```bash
ch-operator plan generate production --operation backup
```

### Password Substitution

```bash
# Provide passwords for user creation
export APP_PASSWORD=secret123
ch-operator plan generate production
ch-operator apply production
```

## Summary

The plan workflow provides:
- ✅ Safety through review and validation
- ✅ Predictability with detailed plans
- ✅ Rollback capability
- ✅ Audit trail
- ✅ Dry-run testing

Always follow: **Plan → Validate → Apply**
