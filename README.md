# ClickHouse Operator CLI

A production-grade Python CLI tool for managing ClickHouse OSS and Cloud setups. Provides unified schema management, plan-based migrations, monitoring, backup, scaling, and all ClickHouse operations through a single command-line interface.

## Features

- **Unified Codebase**: Single codebase for both OSS and Cloud (parameter-driven)
- **Plan Workflow**: Terraform-like workflow (Plan → Validate → Apply)
- **Complete Object Support**: Databases, tables (all engines), views, materialized views, users, roles, grants
- **Dry-Run Mode**: Preview all changes before applying
- **Schema Management**: Parse, compare, generate, and migrate DDL
- **Monitoring**: Health checks, metrics collection, alerting
- **Backup & Recovery**: Full and table-level backups with S3 integration
- **Scaling**: Horizontal and vertical scaling with automatic settings adjustment
- **Performance**: Query analysis and optimization recommendations
- **Security**: User and role management with audit logging
- **Disaster Recovery**: Replication monitoring and failover procedures

## Installation

```bash
# Install from source (editable mode for development)
pip install -e .

# Test installation before publishing (builds and installs from local package)
python -m build
pip install dist/clickhouse_operator-*.whl

# Or install from PyPI (when published)
pip install clickhouse-operator
```

### Testing Before Publishing

You can test the package installation before publishing to PyPI:

1. **Build and install locally** (simulates a real installation):
   ```bash
   # Build the package
   python -m build
   
   # Install from the built wheel
   pip install dist/clickhouse_operator-*.whl
   
   # Or install from source distribution
   pip install dist/clickhouse_operator-*.tar.gz
   ```

2. **Test on TestPyPI** (recommended for testing the full publishing workflow):
   ```bash
   # Build the package
   python -m build
   
   # Upload to TestPyPI
   python -m twine upload --repository testpypi dist/*
   
   # Install from TestPyPI
   pip install --index-url https://test.pypi.org/simple/ clickhouse-operator
   ```

Note: You'll need `build` and `twine` packages installed:
```bash
pip install build twine
```

## Quick Start

```bash
# Add a setup
ch-operator setup add us-e1 --config-file config.yaml

# Generate migration plan
ch-operator plan us-e1 --operation schema_migrate

# Validate plan
ch-operator plan validate us-e1

# Apply plan
ch-operator apply us-e1 --auto-approve

# Or use direct command (generates plan internally)
ch-operator schema migrate us-e1 --dry-run
```

## Documentation

See `docs/` for comprehensive documentation:
- Getting Started Guide
- Plan Workflow
- All Object Types Support
- Parameter Configuration
- Command Reference

## License

MIT

