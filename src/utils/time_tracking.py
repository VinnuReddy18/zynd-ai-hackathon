"""
Golden Hour Response - Time Tracking Utilities
Golden hour countdown and timeline management.
"""

from datetime import datetime, timedelta
from typing import Optional, Callable, List
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TimeRemainingColumn
import asyncio
import threading


console = Console()


class GoldenHourTimer:
    """
    Tracks the golden hour countdown for an emergency.
    The "Golden Hour" is the critical 60-minute window after trauma.
    """
    
    GOLDEN_HOUR_MINUTES = 60
    
    # Warning thresholds (minutes remaining)
    CRITICAL_THRESHOLD = 10
    WARNING_THRESHOLD = 20
    CAUTION_THRESHOLD = 30
    
    def __init__(
        self,
        emergency_id: str,
        start_time: Optional[datetime] = None,
        on_critical: Optional[Callable] = None,
        on_expired: Optional[Callable] = None
    ):
        """
        Initialize golden hour timer.
        
        Args:
            emergency_id: ID of the emergency being tracked
            start_time: When the emergency started (default: now)
            on_critical: Callback when entering critical phase (<10 min)
            on_expired: Callback when golden hour expires
        """
        self.emergency_id = emergency_id
        self.start_time = start_time or datetime.now()
        self.deadline = self.start_time + timedelta(minutes=self.GOLDEN_HOUR_MINUTES)
        
        self.on_critical = on_critical
        self.on_expired = on_expired
        
        self._critical_triggered = False
        self._expired_triggered = False
        self._monitoring = False
        self._timeline: List[dict] = []
        
        self.add_event("Timer started", {"deadline": self.deadline.isoformat()})
    
    @property
    def elapsed_minutes(self) -> float:
        """Minutes elapsed since emergency start."""
        delta = datetime.now() - self.start_time
        return delta.total_seconds() / 60
    
    @property
    def remaining_minutes(self) -> float:
        """Minutes remaining until golden hour deadline."""
        delta = self.deadline - datetime.now()
        return max(0, delta.total_seconds() / 60)
    
    @property
    def remaining_seconds(self) -> int:
        """Seconds remaining until golden hour deadline."""
        return int(self.remaining_minutes * 60)
    
    @property
    def progress_percentage(self) -> float:
        """Percentage of golden hour elapsed (0-100)."""
        return min(100, (self.elapsed_minutes / self.GOLDEN_HOUR_MINUTES) * 100)
    
    @property
    def is_expired(self) -> bool:
        """Check if golden hour has passed."""
        return self.remaining_minutes <= 0
    
    @property
    def is_critical(self) -> bool:
        """Check if in critical phase (<10 min remaining)."""
        return self.remaining_minutes <= self.CRITICAL_THRESHOLD
    
    @property
    def status_color(self) -> str:
        """Get color for status display based on time remaining."""
        remaining = self.remaining_minutes
        if remaining <= self.CRITICAL_THRESHOLD:
            return "red"
        elif remaining <= self.WARNING_THRESHOLD:
            return "yellow"
        elif remaining <= self.CAUTION_THRESHOLD:
            return "orange1"
        else:
            return "green"
    
    @property
    def status_emoji(self) -> str:
        """Get emoji for status display."""
        remaining = self.remaining_minutes
        if remaining <= 0:
            return "💀"
        elif remaining <= self.CRITICAL_THRESHOLD:
            return "🚨"
        elif remaining <= self.WARNING_THRESHOLD:
            return "⚠️"
        elif remaining <= self.CAUTION_THRESHOLD:
            return "⏰"
        else:
            return "✅"
    
    def format_remaining(self) -> str:
        """Format remaining time as MM:SS."""
        seconds = self.remaining_seconds
        if seconds <= 0:
            return "EXPIRED"
        minutes = seconds // 60
        secs = seconds % 60
        return f"{minutes:02d}:{secs:02d}"
    
    def add_event(self, event: str, details: Optional[dict] = None):
        """Add an event to the timeline."""
        self._timeline.append({
            "timestamp": datetime.now().isoformat(),
            "elapsed_minutes": round(self.elapsed_minutes, 1),
            "remaining_minutes": round(self.remaining_minutes, 1),
            "event": event,
            "details": details or {}
        })
    
    def get_timeline(self) -> List[dict]:
        """Get the full timeline of events."""
        return self._timeline.copy()
    
    def get_status_dict(self) -> dict:
        """Get current status as dictionary."""
        return {
            "emergency_id": self.emergency_id,
            "start_time": self.start_time.isoformat(),
            "deadline": self.deadline.isoformat(),
            "elapsed_minutes": round(self.elapsed_minutes, 1),
            "remaining_minutes": round(self.remaining_minutes, 1),
            "remaining_formatted": self.format_remaining(),
            "progress_percentage": round(self.progress_percentage, 1),
            "is_expired": self.is_expired,
            "is_critical": self.is_critical,
            "status_color": self.status_color,
            "status_emoji": self.status_emoji
        }
    
    def check_thresholds(self):
        """Check and trigger threshold callbacks."""
        if self.is_critical and not self._critical_triggered:
            self._critical_triggered = True
            self.add_event("Entered CRITICAL phase", {"remaining": self.remaining_minutes})
            if self.on_critical:
                self.on_critical(self)
        
        if self.is_expired and not self._expired_triggered:
            self._expired_triggered = True
            self.add_event("Golden Hour EXPIRED")
            if self.on_expired:
                self.on_expired(self)
    
    async def monitor_async(self, interval_seconds: int = 5):
        """
        Async monitoring loop that checks thresholds periodically.
        
        Args:
            interval_seconds: How often to check (default 5 seconds)
        """
        self._monitoring = True
        while self._monitoring and not self.is_expired:
            self.check_thresholds()
            await asyncio.sleep(interval_seconds)
        
        # Final check
        self.check_thresholds()
    
    def stop_monitoring(self):
        """Stop the monitoring loop."""
        self._monitoring = False
    
    def print_status(self):
        """Print current status to console."""
        status = self.get_status_dict()
        console.print(
            f"[{status['status_color']}]{status['status_emoji']} "
            f"Emergency {self.emergency_id}: "
            f"{status['remaining_formatted']} remaining "
            f"({status['progress_percentage']:.0f}% elapsed)[/{status['status_color']}]"
        )


def format_duration(minutes: float) -> str:
    """Format minutes as human-readable duration."""
    if minutes < 1:
        return f"{int(minutes * 60)} seconds"
    elif minutes < 60:
        return f"{int(minutes)} min"
    else:
        hours = int(minutes // 60)
        mins = int(minutes % 60)
        return f"{hours}h {mins}m"


def get_urgency_level(remaining_minutes: float) -> str:
    """Get urgency level description based on remaining time."""
    if remaining_minutes <= 0:
        return "EXPIRED - Time Critical"
    elif remaining_minutes <= 10:
        return "CRITICAL - Immediate Action Required"
    elif remaining_minutes <= 20:
        return "URGENT - Expedite All Processes"
    elif remaining_minutes <= 30:
        return "HIGH - Monitor Closely"
    else:
        return "NORMAL - On Track"
