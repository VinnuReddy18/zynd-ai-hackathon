"""
Golden Hour Response - Logging Configuration
Structured logging with rich console output.
"""

import structlog
from rich.console import Console
from rich.logging import RichHandler
import logging
from datetime import datetime
from typing import Optional


# Rich console for pretty output
console = Console()


def setup_logging(
    level: str = "INFO",
    log_file: Optional[str] = None,
    show_timestamps: bool = True
) -> structlog.BoundLogger:
    """
    Configure structured logging with rich output.
    
    Args:
        level: Log level (DEBUG, INFO, WARNING, ERROR)
        log_file: Optional file path for log output
        show_timestamps: Whether to show timestamps
    
    Returns:
        Configured logger instance
    """
    # Set up standard logging with Rich handler
    handlers = [
        RichHandler(
            console=console,
            show_time=show_timestamps,
            show_path=False,
            markup=True,
            rich_tracebacks=True
        )
    ]
    
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setFormatter(
            logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        )
        handlers.append(file_handler)
    
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format="%(message)s",
        handlers=handlers
    )
    
    # Configure structlog
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.StackInfoRenderer(),
            structlog.dev.set_exc_info,
            structlog.processors.TimeStamper(fmt="ISO"),
            structlog.dev.ConsoleRenderer(colors=True)
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(logging, level.upper())
        ),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )
    
    return structlog.get_logger()


def get_logger(name: str = "golden-hour") -> structlog.BoundLogger:
    """Get a logger instance with a specific name."""
    return structlog.get_logger(name)


# Pre-configured loggers for different components
def get_agent_logger(agent_type: str, agent_id: str) -> structlog.BoundLogger:
    """Get a logger for a specific agent."""
    return structlog.get_logger().bind(
        agent_type=agent_type,
        agent_id=agent_id
    )


def get_emergency_logger(emergency_id: str) -> structlog.BoundLogger:
    """Get a logger bound to a specific emergency."""
    return structlog.get_logger().bind(
        emergency_id=emergency_id
    )


# Console output helpers
def print_header(title: str):
    """Print a formatted header."""
    console.print(f"\n[bold blue]{'='*60}[/bold blue]")
    console.print(f"[bold white]{title.center(60)}[/bold white]")
    console.print(f"[bold blue]{'='*60}[/bold blue]\n")


def print_success(message: str):
    """Print a success message."""
    console.print(f"[green]✓[/green] {message}")


def print_warning(message: str):
    """Print a warning message."""
    console.print(f"[yellow]⚠[/yellow] {message}")


def print_error(message: str):
    """Print an error message."""
    console.print(f"[red]✗[/red] {message}")


def print_info(message: str):
    """Print an info message."""
    console.print(f"[blue]ℹ[/blue] {message}")


def print_emergency(emergency_id: str, message: str):
    """Print emergency-related message."""
    console.print(f"[red bold]🚨 [{emergency_id}][/red bold] {message}")


def print_ambulance(ambulance_id: str, message: str):
    """Print ambulance-related message."""
    console.print(f"[orange1]🚑 [{ambulance_id}][/orange1] {message}")


def print_hospital(hospital_id: str, message: str):
    """Print hospital-related message."""
    console.print(f"[cyan]🏥 [{hospital_id}][/cyan] {message}")


def print_doctor(doctor_id: str, message: str):
    """Print doctor-related message."""
    console.print(f"[magenta]👨‍⚕️ [{doctor_id}][/magenta] {message}")


def print_dispatch(message: str):
    """Print dispatch-related message."""
    console.print(f"[bold yellow]📡 [DISPATCH][/bold yellow] {message}")


def print_message_sent(from_agent: str, to_agent: str, msg_type: str):
    """Print message transmission log."""
    console.print(
        f"[dim]📤 {from_agent} → {to_agent} [{msg_type}][/dim]"
    )


def print_message_received(from_agent: str, to_agent: str, msg_type: str):
    """Print message receipt log."""
    console.print(
        f"[dim]📥 {to_agent} ← {from_agent} [{msg_type}][/dim]"
    )
