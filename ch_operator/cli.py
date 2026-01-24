"""Comprehensive CLI interface with plan workflow and all commands."""

import sys
import logging
from typing import Optional
import click
from rich.console import Console

from ch_operator.config import ConfigManager, SetupConfig
from ch_operator.storage.config_store import ConfigStore
from ch_operator.migrations.engine import MigrationEngine
from ch_operator.migrations.planner import PlanGenerator
from ch_operator.migrations.validator import PlanValidator
from ch_operator.migrations.applier import PlanApplier
from ch_operator.migrations.rollback import MigrationRollback
from ch_operator.storage.plan_store import PlanStore
from ch_operator.storage.schema_store import SchemaStore
from ch_operator.clients.clickhouse import ClickHouseClient
from ch_operator.clients.kubernetes import KubernetesClient
from ch_operator.schema.generator import DDLGenerator
from ch_operator.schema.comparator import SchemaComparator
from ch_operator.schema.parser import SchemaParser
from ch_operator.monitoring.health import HealthChecker
from ch_operator.monitoring.metrics import MetricsCollector
from ch_operator.monitoring.alerts import AlertChecker
from ch_operator.backup.manager import BackupManager
from ch_operator.backup.restore import RestoreManager
from ch_operator.backup.verification import BackupVerifier
from ch_operator.scaling.horizontal import HorizontalScaler
from ch_operator.scaling.vertical import VerticalScaler
from ch_operator.performance.analyzer import PerformanceAnalyzer
from ch_operator.performance.optimizer import PerformanceOptimizer
from ch_operator.data.partitions import PartitionManager
from ch_operator.data.ttl import TTLManager
from ch_operator.security.users import UserManager
from ch_operator.security.audit import AuditLogViewer
from ch_operator.disaster_recovery.replication import ReplicationMonitor
from ch_operator.disaster_recovery.consistency import ConsistencyChecker
from ch_operator.common.logging import setup_logging
from ch_operator.common.output import OutputFormatter, OutputFormat
from ch_operator.common.errors import ClickHouseOperatorError, handle_error

console = Console()
logger = logging.getLogger(__name__)


@click.group()
@click.option('--config', default=None, help='Path to config file')
@click.option('--log-level', default='INFO', help='Log level')
@click.option('--output-format', default='table', type=click.Choice(['table', 'json']), help='Output format')
@click.pass_context
def cli(ctx, config, log_level, output_format):
    """ClickHouse Operator CLI - Production-grade tool for managing ClickHouse."""
    ctx.ensure_object(dict)
    ctx.obj['config_manager'] = ConfigManager(config)
    ctx.obj['output_format'] = OutputFormat(output_format)
    
    # Setup logging
    setup_logging(level=log_level)
    
    # Setup output formatter
    ctx.obj['formatter'] = OutputFormatter(format_type=ctx.obj['output_format'])


@cli.group()
def setup():
    """Manage setups."""
    pass


@setup.command('add')
@click.argument('name')
@click.option('--config-file', required=True, help='Path to setup config file')
@click.pass_context
def setup_add(ctx, name, config_file):
    """Add a new setup."""
    try:
        config_manager = ctx.obj['config_manager']
        # Load config from file and add
        import yaml
        with open(config_file, 'r') as f:
            setup_config = yaml.safe_load(f)
        config_manager.add_setup(name, setup_config)
        console.print(f"[green]Setup '{name}' added successfully[/green]")
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@setup.command('list')
@click.pass_context
def setup_list(ctx):
    """List all setups."""
    try:
        config_manager = ctx.obj['config_manager']
        setups = config_manager.list_setups()
        formatter = ctx.obj['formatter']
        formatter.print_table([{"name": s} for s in setups])
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@cli.group()
def plan():
    """Plan workflow commands."""
    pass


@plan.command('generate')
@click.argument('setup')
@click.option('--operation', default='schema_migrate', help='Operation type')
@click.option('--dry-run', is_flag=True, help='Dry run mode')
@click.pass_context
def plan_generate(ctx, setup, operation, dry_run):
    """Generate a migration plan."""
    try:
        config_store = ConfigStore(ctx.obj['config_manager'])
        setup_config = config_store.get_setup(setup)
        
        # Initialize migration engine
        engine = MigrationEngine(setup_config)
        
        # Generate plan
        result = engine.migrate(
            setup_config.schema.ddl_file,
            dry_run=dry_run,
            auto_approve=False
        )
        
        formatter = ctx.obj['formatter']
        if result.get('plan_id'):
            formatter.print_success(f"Plan generated: {result['plan_id']}")
            formatter.print_plan(result)
        else:
            formatter.print_info(result.get('message', 'No changes'))
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(handle_error(e))


@plan.command('validate')
@click.argument('setup')
@click.option('--plan-id', help='Plan ID to validate (default: latest)')
@click.option('--dry-run', is_flag=True, help='Dry run mode')
@click.pass_context
def plan_validate(ctx, setup, plan_id, dry_run):
    """Validate a plan."""
    try:
        plan_store = PlanStore()
        if not plan_id:
            latest = plan_store.get_latest_plan(setup)
            if not latest:
                console.print(f"[red]No plans found for setup {setup}[/red]")
                sys.exit(1)
            plan_id = latest['plan_id']
        
        plan = plan_store.load_plan(setup, plan_id)
        if not plan:
            console.print(f"[red]Plan {plan_id} not found[/red]")
            sys.exit(1)
        
        config_store = ConfigStore(ctx.obj['config_manager'])
        setup_config = config_store.get_setup(setup)
        ch_client = ClickHouseClient(setup_config.clickhouse)
        validator = PlanValidator(ch_client)
        
        result = validator.validate(plan, dry_run=dry_run)
        
        formatter = ctx.obj['formatter']
        if result['valid']:
            formatter.print_success("Plan validation passed")
            if result['warnings']:
                for warning in result['warnings']:
                    formatter.print_warning(warning)
        else:
            formatter.print_error("Plan validation failed")
            for error in result['errors']:
                formatter.print_error(f"  - {error}")
            sys.exit(1)
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(handle_error(e))


@plan.command('show')
@click.argument('setup')
@click.option('--plan-id', help='Plan ID to show (default: latest)')
@click.pass_context
def plan_show(ctx, setup, plan_id):
    """Show a plan."""
    try:
        plan_store = PlanStore()
        if not plan_id:
            latest = plan_store.get_latest_plan(setup)
            if not latest:
                console.print(f"[red]No plans found for setup {setup}[/red]")
                sys.exit(1)
            plan_id = latest['plan_id']
        
        plan = plan_store.load_plan(setup, plan_id)
        if not plan:
            console.print(f"[red]Plan {plan_id} not found[/red]")
            sys.exit(1)
        
        formatter = ctx.obj['formatter']
        formatter.print_plan(plan)
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(handle_error(e))


@cli.command('apply')
@click.argument('setup')
@click.option('--plan-id', help='Plan ID to apply (default: latest)')
@click.option('--auto-approve', is_flag=True, help='Auto approve plan')
@click.option('--dry-run', is_flag=True, help='Dry run mode')
@click.pass_context
def apply(ctx, setup, plan_id, auto_approve, dry_run):
    """Apply a plan."""
    try:
        config_store = ConfigStore(ctx.obj['config_manager'])
        setup_config = config_store.get_setup(setup)
        
        engine = MigrationEngine(setup_config)
        
        if plan_id:
            # Apply specific plan
            plan_store = PlanStore()
            plan = plan_store.load_plan(setup, plan_id)
            if not plan:
                console.print(f"[red]Plan {plan_id} not found[/red]")
                sys.exit(1)
            
            ch_client = ClickHouseClient(setup_config.clickhouse)
            applier = PlanApplier(ch_client)
            result = applier.apply(plan, dry_run=dry_run)
        else:
            # Generate and apply
            result = engine.migrate(
                setup_config.schema.ddl_file,
                dry_run=dry_run,
                auto_approve=auto_approve
            )
        
        formatter = ctx.obj['formatter']
        if result.get('status') == 'success':
            formatter.print_success("Plan applied successfully")
        elif result.get('status') == 'dry_run':
            formatter.print_dry_run("Plan would be applied (dry-run)")
        else:
            formatter.print_error(f"Plan application failed: {result.get('error')}")
            sys.exit(1)
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(handle_error(e))


@cli.command('schema')
@click.argument('setup')
@click.option('--diff', is_flag=True, help='Show diff between file and live schema')
@click.option('--dry-run', is_flag=True, help='Dry run mode')
@click.pass_context
def schema_cmd(ctx, setup, diff, dry_run):
    """Schema management commands."""
    try:
        config_store = ConfigStore(ctx.obj['config_manager'])
        setup_config = config_store.get_setup(setup)
        
        ch_client = ClickHouseClient(setup_config.clickhouse)
        parser = SchemaParser()
        comparator = SchemaComparator(ch_client)
        
        # Parse file schema
        file_schema = parser.parse_ddl_file(
            setup_config.schema.ddl_file,
            setup_config.cluster.use_on_cluster if setup_config.cluster else False,
            setup_config.cluster.name if setup_config.cluster else None
        )
        
        if diff:
            # Fetch live schema and compare
            live_schema = comparator.fetch_live_schema(
                ch_client,
                setup_config.cluster.use_on_cluster if setup_config.cluster else False,
                setup_config.cluster.name if setup_config.cluster else None,
                dry_run=dry_run
            )
            
            schema_diff = comparator.compare(file_schema, live_schema)
            
            formatter = ctx.obj['formatter']
            if schema_diff.has_changes():
                formatter.print_info("Schema differences detected:")
                # Print diff summary
                diff_summary = {
                    "databases": len(schema_diff.databases.added) + len(schema_diff.databases.modified),
                    "tables": len(schema_diff.tables.added) + len(schema_diff.tables.modified),
                    "views": len(schema_diff.views.added) + len(schema_diff.views.modified),
                    "users": len(schema_diff.users.added) + len(schema_diff.users.modified)
                }
                formatter.print_table([diff_summary])
            else:
                formatter.print_success("No schema differences")
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(handle_error(e))


@cli.command('health')
@click.argument('setup')
@click.option('--dry-run', is_flag=True, help='Dry run mode')
@click.pass_context
def health(ctx, setup, dry_run):
    """Check cluster health."""
    try:
        config_store = ConfigStore(ctx.obj['config_manager'])
        setup_config = config_store.get_setup(setup)
        
        ch_client = ClickHouseClient(setup_config.clickhouse)
        health_checker = HealthChecker(ch_client)
        
        result = health_checker.check_health(dry_run=dry_run)
        
        formatter = ctx.obj['formatter']
        if result.get('healthy'):
            formatter.print_success("Cluster is healthy")
        else:
            formatter.print_error("Cluster health check failed")
        
        formatter.print_table([result])
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(handle_error(e))


@cli.command('backup')
@click.argument('setup')
@click.option('--type', default='full', help='Backup type (full, database, table)')
@click.option('--s3-bucket', help='S3 bucket for backup')
@click.option('--dry-run', is_flag=True, help='Dry run mode')
@click.pass_context
def backup(ctx, setup, type, s3_bucket, dry_run):
    """Create a backup."""
    try:
        config_store = ConfigStore(ctx.obj['config_manager'])
        setup_config = config_store.get_setup(setup)
        
        ch_client = ClickHouseClient(setup_config.clickhouse)
        aws_client = None  # Would initialize if S3 configured
        backup_manager = BackupManager(ch_client, aws_client)
        
        result = backup_manager.create_backup(
            setup,
            backup_type=type,
            s3_bucket=s3_bucket,
            dry_run=dry_run
        )
        
        formatter = ctx.obj['formatter']
        if result.get('status') == 'success':
            formatter.print_success(f"Backup created: {result.get('backup_id')}")
        else:
            formatter.print_error(f"Backup failed: {result.get('error')}")
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(handle_error(e))


def main():
    """Main entry point."""
    try:
        cli()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
        sys.exit(130)
    except Exception as e:
        console.print(f"[red]Unexpected error: {e}[/red]")
        sys.exit(1)


if __name__ == '__main__':
    main()

