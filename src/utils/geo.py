"""
Golden Hour Response - Geographic Utilities
Distance calculations and GPS utilities for ambulance routing.
"""

from geopy.distance import geodesic
from typing import Tuple, List, Optional
from ..models import Location
import math


def calculate_distance_km(
    point1: Tuple[float, float] | Location,
    point2: Tuple[float, float] | Location
) -> float:
    """
    Calculate distance between two points in kilometers.
    
    Args:
        point1: (latitude, longitude) or Location object
        point2: (latitude, longitude) or Location object
    
    Returns:
        Distance in kilometers
    """
    if isinstance(point1, Location):
        point1 = point1.to_tuple()
    if isinstance(point2, Location):
        point2 = point2.to_tuple()
    
    return geodesic(point1, point2).kilometers


def estimate_travel_time_minutes(
    distance_km: float,
    average_speed_kmh: float = 60,
    is_emergency: bool = True
) -> float:
    """
    Estimate travel time based on distance.
    
    Args:
        distance_km: Distance in kilometers
        average_speed_kmh: Average speed (default 60 km/h for emergency)
        is_emergency: If True, uses faster emergency speed
    
    Returns:
        Estimated time in minutes
    """
    if is_emergency:
        # Emergency vehicles can travel faster with sirens
        average_speed_kmh = 80
    
    if average_speed_kmh <= 0:
        return float('inf')
    
    hours = distance_km / average_speed_kmh
    return hours * 60


def find_nearest(
    target: Tuple[float, float] | Location,
    candidates: List[Tuple[str, Tuple[float, float] | Location]],
    max_distance_km: Optional[float] = None
) -> List[Tuple[str, float]]:
    """
    Find nearest candidates to a target location.
    
    Args:
        target: Target location
        candidates: List of (id, location) tuples
        max_distance_km: Maximum distance filter (optional)
    
    Returns:
        List of (id, distance_km) sorted by distance
    """
    distances = []
    
    for candidate_id, candidate_location in candidates:
        distance = calculate_distance_km(target, candidate_location)
        if max_distance_km is None or distance <= max_distance_km:
            distances.append((candidate_id, distance))
    
    # Sort by distance
    distances.sort(key=lambda x: x[1])
    
    return distances


def get_bearing(
    point1: Tuple[float, float],
    point2: Tuple[float, float]
) -> float:
    """
    Calculate bearing (direction) from point1 to point2.
    
    Returns:
        Bearing in degrees (0-360, where 0=North, 90=East)
    """
    lat1, lon1 = math.radians(point1[0]), math.radians(point1[1])
    lat2, lon2 = math.radians(point2[0]), math.radians(point2[1])
    
    dlon = lon2 - lon1
    
    x = math.sin(dlon) * math.cos(lat2)
    y = math.cos(lat1) * math.sin(lat2) - math.sin(lat1) * math.cos(lat2) * math.cos(dlon)
    
    bearing = math.atan2(x, y)
    bearing = math.degrees(bearing)
    bearing = (bearing + 360) % 360
    
    return bearing


def bearing_to_direction(bearing: float) -> str:
    """Convert bearing to cardinal direction."""
    directions = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW']
    index = round(bearing / 45) % 8
    return directions[index]


def simulate_movement(
    current: Tuple[float, float],
    destination: Tuple[float, float],
    speed_kmh: float,
    time_seconds: float
) -> Tuple[float, float]:
    """
    Simulate movement towards destination.
    
    Args:
        current: Current position (lat, lon)
        destination: Destination position (lat, lon)
        speed_kmh: Speed in km/h
        time_seconds: Time elapsed in seconds
    
    Returns:
        New position (lat, lon)
    """
    distance_km = calculate_distance_km(current, destination)
    travel_distance_km = (speed_kmh / 3600) * time_seconds
    
    if travel_distance_km >= distance_km:
        return destination
    
    # Calculate fraction of journey completed
    fraction = travel_distance_km / distance_km if distance_km > 0 else 1.0
    
    # Linear interpolation
    new_lat = current[0] + (destination[0] - current[0]) * fraction
    new_lon = current[1] + (destination[1] - current[1]) * fraction
    
    return (new_lat, new_lon)


# Pre-defined city locations for simulation (Indian cities)
SIMULATION_LOCATIONS = {
    "mumbai_central": Location(latitude=18.9667, longitude=72.8333, address="Mumbai Central"),
    "mumbai_bandra": Location(latitude=19.0596, longitude=72.8295, address="Bandra, Mumbai"),
    "mumbai_andheri": Location(latitude=19.1136, longitude=72.8697, address="Andheri, Mumbai"),
    "delhi_central": Location(latitude=28.6139, longitude=77.2090, address="Central Delhi"),
    "bangalore_central": Location(latitude=12.9716, longitude=77.5946, address="Bangalore Central"),
    "chennai_central": Location(latitude=13.0827, longitude=80.2707, address="Chennai Central"),
}
