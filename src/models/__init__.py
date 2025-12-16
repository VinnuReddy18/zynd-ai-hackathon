"""
Golden Hour Response - Models Package
"""

from .emergency import (
    # Enums
    EmergencyType,
    Severity,
    EmergencyStatus,
    AgentStatus,
    ConsciousnessLevel,
    
    # Core models
    Location,
    PatientVitals,
    PatientInfo,
    Emergency,
    
    # Agent resources
    AmbulanceInfo,
    HospitalInfo,
    DoctorInfo,
    
    # Communication
    GoldenHourMessage,
    DispatchAssignment,
)

__all__ = [
    "EmergencyType",
    "Severity", 
    "EmergencyStatus",
    "AgentStatus",
    "ConsciousnessLevel",
    "Location",
    "PatientVitals",
    "PatientInfo",
    "Emergency",
    "AmbulanceInfo",
    "HospitalInfo",
    "DoctorInfo",
    "GoldenHourMessage",
    "DispatchAssignment",
]
