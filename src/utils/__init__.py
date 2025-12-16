"""
Golden Hour Response - Utilities Package
"""

from .geo import (
    calculate_distance_km,
    estimate_travel_time_minutes,
    find_nearest,
    get_bearing,
    bearing_to_direction,
    simulate_movement,
    SIMULATION_LOCATIONS,
)

from .time_tracking import (
    GoldenHourTimer,
    format_duration,
    get_urgency_level,
)

from .logging_config import (
    setup_logging,
    get_logger,
    get_agent_logger,
    get_emergency_logger,
    console,
    print_header,
    print_success,
    print_warning,
    print_error,
    print_info,
    print_emergency,
    print_ambulance,
    print_hospital,
    print_doctor,
    print_dispatch,
    print_message_sent,
    print_message_received,
)

__all__ = [
    # Geo
    "calculate_distance_km",
    "estimate_travel_time_minutes",
    "find_nearest",
    "get_bearing",
    "bearing_to_direction",
    "simulate_movement",
    "SIMULATION_LOCATIONS",
    
    # Time tracking
    "GoldenHourTimer",
    "format_duration",
    "get_urgency_level",
    
    # Logging
    "setup_logging",
    "get_logger",
    "get_agent_logger",
    "get_emergency_logger",
    "console",
    "print_header",
    "print_success",
    "print_warning", 
    "print_error",
    "print_info",
    "print_emergency",
    "print_ambulance",
    "print_hospital",
    "print_doctor",
    "print_dispatch",
    "print_message_sent",
    "print_message_received",
]
