"""Output formatting with table and JSON formats using rich."""

import json
from typing import Any, Dict, List, Optional
from enum import Enum

from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn
from tabulate import tabulate


class OutputFormat(str, Enum):
    """Output format options."""
    TABLE = "table"
    JSON = "json"


class OutputFormatter:
    """Formatter for CLI output."""
    
    def __init__(self, format_type: OutputFormat = OutputFormat.TABLE, color: bool = True):
        self.format_type = format_type
        self.console = Console(force_terminal=color)
    
    def print_table(self, data: List[Dict[str, Any]], title: Optional[str] = None) -> None:
        """Print data as a table."""
        if self.format_type == OutputFormat.JSON:
            self.print_json(data)
            return
        
        if not data:
            self.console.print("No data to display")
            return
        
        # Get all keys from all rows
        all_keys = set()
        for row in data:
            all_keys.update(row.keys())
        
        # Create rich table
        table = Table(title=title, show_header=True, header_style="bold magenta")
        
        # Add columns
        for key in sorted(all_keys):
            table.add_column(key, style="cyan")
        
        # Add rows
        for row in data:
            table.add_row(*[str(row.get(key, "")) for key in sorted(all_keys)])
        
        self.console.print(table)
    
    def print_json(self, data: Any) -> None:
        """Print data as JSON."""
        if isinstance(data, (dict, list)):
            print(json.dumps(data, indent=2, default=str))
        else:
            print(json.dumps({"result": data}, indent=2, default=str))
    
    def print_plan(self, plan: Dict[str, Any]) -> None:
        """Print execution plan in formatted way."""
        if self.format_type == OutputFormat.JSON:
            self.print_json(plan)
            return
        
        # Print plan header
        self.console.print(f"\n[bold]Execution Plan: {plan.get('plan_id', 'unknown')}[/bold]")
        self.console.print(f"Setup: {plan.get('setup')}")
        self.console.print(f"Operation: {plan.get('operation')}")
        self.console.print(f"Generated: {plan.get('generated_at', 'unknown')}\n")
        
        # Print steps
        steps = plan.get('steps', [])
        if steps:
            table = Table(title="Steps", show_header=True, header_style="bold")
            table.add_column("Step", style="cyan")
            table.add_column("Operation", style="yellow")
            table.add_column("Target", style="green")
            table.add_column("Type", style="blue")
            table.add_column("Risk", style="red")
            
            for step in steps:
                table.add_row(
                    str(step.get('step_id', '')),
                    step.get('operation', ''),
                    step.get('target', ''),
                    step.get('type', ''),
                    step.get('risk_level', '')
                )
            
            self.console.print(table)
        
        # Print summary
        summary = plan.get('summary', {})
        if summary:
            self.console.print("\n[bold]Summary:[/bold]")
            for key, value in summary.items():
                self.console.print(f"  {key}: {value}")
    
    def print_error(self, message: str) -> None:
        """Print error message."""
        self.console.print(f"[bold red]Error:[/bold red] {message}")
    
    def print_warning(self, message: str) -> None:
        """Print warning message."""
        self.console.print(f"[bold yellow]Warning:[/bold yellow] {message}")
    
    def print_success(self, message: str) -> None:
        """Print success message."""
        self.console.print(f"[bold green]Success:[/bold green] {message}")
    
    def print_info(self, message: str) -> None:
        """Print info message."""
        self.console.print(f"[bold blue]Info:[/bold blue] {message}")
    
    def print_dry_run(self, message: str) -> None:
        """Print dry-run message."""
        self.console.print(f"[bold cyan][DRY-RUN][/bold cyan] {message}")
    
    def progress(self) -> Progress:
        """Create a progress bar."""
        return Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=self.console
        )


def format_output(data: Any, format_type: str = "table") -> str:
    """Format output data."""
    formatter = OutputFormatter(format_type=OutputFormat(format_type))
    
    if isinstance(data, list) and data and isinstance(data[0], dict):
        formatter.print_table(data)
    elif isinstance(data, dict):
        if format_type == "json":
            formatter.print_json(data)
        else:
            # Try to format as table if it's a list-like structure
            if 'steps' in data:
                formatter.print_plan(data)
            else:
                formatter.print_json(data)
    else:
        formatter.print_json(data)
    
    return ""

