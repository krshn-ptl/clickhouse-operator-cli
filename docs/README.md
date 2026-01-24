# ClickHouse Operator Documentation

Complete documentation for the ClickHouse Operator CLI.

## Getting Started

- [Getting Started Guide](getting-started.md) - Installation and quick start
- [Plan Workflow](plan-workflow.md) - Understanding the plan workflow
- [Command Reference](command-reference.md) - Complete command reference

## Examples

- [Basic Setup](examples/basic-setup.md) - Simple local setup
- [Kubernetes Setup](examples/kubernetes-setup.md) - Kubernetes-managed cluster
- [Cloud Setup](examples/cloud-setup.md) - ClickHouse Cloud setup
- [Multiple Engines](examples/multiple-engines.md) - Using different table engines

## Guides

- [Schema Migration Guide](guides/schema-migration.md) - Complete migration workflow
- [Backup and Restore](guides/backup-and-restore.md) - Backup and restore operations
- [Scaling Guide](guides/scaling.md) - Horizontal and vertical scaling
- [Monitoring Guide](guides/monitoring.md) - Health checks and metrics
- [Security Guide](guides/security.md) - User management and security
- [Troubleshooting Guide](guides/troubleshooting.md) - Common issues and solutions

## Quick Links

### Common Tasks

- **Add a setup**: `ch-operator setup add <name> --config-file <file>`
- **Generate plan**: `ch-operator plan generate <setup>`
- **Apply changes**: `ch-operator apply <setup> --auto-approve`
- **Check health**: `ch-operator health <setup>`
- **View differences**: `ch-operator schema <setup> --diff`

### Workflow

1. **Plan**: Generate migration plan
2. **Validate**: Validate the plan
3. **Apply**: Execute the plan

Always use `--dry-run` first to preview changes!

## Support

For issues and questions:
- Check [Troubleshooting Guide](guides/troubleshooting.md)
- Review logs: `~/.ch-operator/logs/ch-operator.log`
- Enable debug: `ch-operator --log-level DEBUG <command>`

