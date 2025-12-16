"""
Golden Hour Response - Data Models
Pydantic models for emergencies, patients, and agent communication.
"""

from pydantic import BaseModel, Field
from enum import Enum
from datetime import datetime
from typing import Optional, Dict, Any, List
import uuid


# ===========================================
# Enums
# ===========================================

class EmergencyType(str, Enum):
    """Types of medical emergencies."""
    CARDIAC = "cardiac"
    TRAUMA = "trauma"
    STROKE = "stroke"
    RESPIRATORY = "respiratory"
    BURNS = "burns"
    POISONING = "poisoning"
    PEDIATRIC = "pediatric"
    OBSTETRIC = "obstetric"
    OTHER = "other"


class Severity(str, Enum):
    """Emergency severity levels."""
    CRITICAL = "critical"      # Immediate life threat
    SEVERE = "severe"          # Serious but stable
    MODERATE = "moderate"      # Requires attention
    MINOR = "minor"            # Non-urgent


class EmergencyStatus(str, Enum):
    """Status of an emergency case."""
    RECEIVED = "received"              # Just received
    DISPATCHING = "dispatching"        # Finding resources
    AMBULANCE_ASSIGNED = "ambulance_assigned"
    AMBULANCE_EN_ROUTE = "ambulance_en_route"
    ON_SCENE = "on_scene"              # Ambulance at location
    PATIENT_LOADED = "patient_loaded"
    EN_ROUTE_HOSPITAL = "en_route_hospital"
    ARRIVED = "arrived"                # At hospital
    COMPLETED = "completed"            # Case closed
    FAILED = "failed"                  # Golden hour missed


class AgentStatus(str, Enum):
    """Status of an agent in the network."""
    ONLINE = "online"
    OFFLINE = "offline"
    BUSY = "busy"
    AVAILABLE = "available"


class ConsciousnessLevel(str, Enum):
    """AVPU consciousness scale."""
    ALERT = "alert"
    VERBAL = "verbal"          # Responds to verbal
    PAIN = "pain"              # Responds to pain
    UNRESPONSIVE = "unresponsive"


# ===========================================
# Location Models
# ===========================================

class Location(BaseModel):
    """Geographic location with coordinates."""
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    address: Optional[str] = None
    
    def to_tuple(self) -> tuple[float, float]:
        return (self.latitude, self.longitude)


# ===========================================
# Patient Models
# ===========================================

class PatientVitals(BaseModel):
    """Real-time patient vital signs."""
    heart_rate: Optional[int] = Field(None, ge=0, le=300, description="BPM")
    systolic_bp: Optional[int] = Field(None, ge=0, le=300)
    diastolic_bp: Optional[int] = Field(None, ge=0, le=200)
    oxygen_saturation: Optional[int] = Field(None, ge=0, le=100, description="SpO2 %")
    respiratory_rate: Optional[int] = Field(None, ge=0, le=60, description="Breaths/min")
    temperature: Optional[float] = Field(None, ge=25, le=45, description="Celsius")
    consciousness: ConsciousnessLevel = ConsciousnessLevel.ALERT
    pain_level: Optional[int] = Field(None, ge=0, le=10)
    
    @property
    def blood_pressure(self) -> str:
        if self.systolic_bp and self.diastolic_bp:
            return f"{self.systolic_bp}/{self.diastolic_bp}"
        return "Unknown"
    
    def is_critical(self) -> bool:
        """Check if vitals indicate critical condition."""
        if self.consciousness == ConsciousnessLevel.UNRESPONSIVE:
            return True
        if self.heart_rate and (self.heart_rate < 40 or self.heart_rate > 150):
            return True
        if self.oxygen_saturation and self.oxygen_saturation < 90:
            return True
        return False


class PatientInfo(BaseModel):
    """Patient demographic and medical information."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    age: Optional[int] = None
    gender: Optional[str] = None
    known_conditions: List[str] = Field(default_factory=list)
    allergies: List[str] = Field(default_factory=list)
    medications: List[str] = Field(default_factory=list)
    chief_complaint: str = ""
    injury_description: Optional[str] = None
    vitals: PatientVitals = Field(default_factory=PatientVitals)


# ===========================================
# Emergency Models
# ===========================================

class Emergency(BaseModel):
    """Complete emergency case record."""
    id: str = Field(default_factory=lambda: f"EMR-{uuid.uuid4().hex[:8].upper()}")
    
    # Basic info
    type: EmergencyType
    severity: Severity
    status: EmergencyStatus = EmergencyStatus.RECEIVED
    
    # Location
    location: Location
    scene_description: Optional[str] = None
    
    # Patient
    patient: PatientInfo = Field(default_factory=PatientInfo)
    num_patients: int = Field(default=1, ge=1)
    
    # Timeline
    created_at: datetime = Field(default_factory=datetime.now)
    golden_hour_deadline: Optional[datetime] = None
    
    # Assignments
    assigned_ambulance_id: Optional[str] = None
    assigned_hospital_id: Optional[str] = None
    assigned_specialists: List[str] = Field(default_factory=list)
    
    # Tracking
    timeline: List[Dict[str, Any]] = Field(default_factory=list)
    
    def model_post_init(self, __context):
        """Set golden hour deadline after initialization."""
        if self.golden_hour_deadline is None:
            from datetime import timedelta
            self.golden_hour_deadline = self.created_at + timedelta(hours=1)
    
    def add_timeline_event(self, event: str, details: Optional[Dict] = None):
        """Add an event to the emergency timeline."""
        self.timeline.append({
            "timestamp": datetime.now().isoformat(),
            "event": event,
            "details": details or {}
        })
    
    @property
    def minutes_remaining(self) -> float:
        """Minutes remaining in golden hour."""
        if self.golden_hour_deadline:
            delta = self.golden_hour_deadline - datetime.now()
            return max(0, delta.total_seconds() / 60)
        return 0
    
    @property
    def is_golden_hour_expired(self) -> bool:
        """Check if golden hour has passed."""
        return self.minutes_remaining <= 0


# ===========================================
# Agent Resource Models
# ===========================================

class AmbulanceInfo(BaseModel):
    """Ambulance unit information."""
    id: str
    name: str
    location: Location
    status: AgentStatus = AgentStatus.AVAILABLE
    capabilities: List[str] = Field(default_factory=list)  # e.g., ["ALS", "pediatric"]
    current_emergency_id: Optional[str] = None
    eta_minutes: Optional[float] = None
    
    # DID info from ZyndAI
    did_identifier: Optional[str] = None


class HospitalInfo(BaseModel):
    """Hospital/facility information."""
    id: str
    name: str
    location: Location
    status: AgentStatus = AgentStatus.AVAILABLE
    
    # Capabilities
    has_trauma_center: bool = False
    has_cardiac_unit: bool = False
    has_stroke_unit: bool = False
    has_burn_unit: bool = False
    has_pediatric_unit: bool = False
    has_nicu: bool = False
    
    # Capacity
    er_beds_available: int = 0
    icu_beds_available: int = 0
    
    # Contact
    er_phone: Optional[str] = None
    
    # DID info from ZyndAI
    did_identifier: Optional[str] = None
    
    def supports_emergency_type(self, emergency_type: EmergencyType) -> bool:
        """Check if hospital can handle this type of emergency."""
        type_to_capability = {
            EmergencyType.CARDIAC: self.has_cardiac_unit,
            EmergencyType.TRAUMA: self.has_trauma_center,
            EmergencyType.STROKE: self.has_stroke_unit,
            EmergencyType.BURNS: self.has_burn_unit,
            EmergencyType.PEDIATRIC: self.has_pediatric_unit,
        }
        # Default to True for general cases
        return type_to_capability.get(emergency_type, True)


class DoctorInfo(BaseModel):
    """Doctor/specialist information."""
    id: str
    name: str
    specialty: str  # e.g., "trauma_surgery", "cardiology"
    status: AgentStatus = AgentStatus.AVAILABLE
    hospital_id: Optional[str] = None
    location: Optional[Location] = None
    
    # Contact
    pager: Optional[str] = None
    
    # DID info from ZyndAI
    did_identifier: Optional[str] = None


# ===========================================
# Message Models (for agent communication)
# ===========================================

class GoldenHourMessage(BaseModel):
    """Standard message format for agent communication."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    type: str  # From MessageType constants
    sender_id: str
    sender_type: str  # dispatch, ambulance, hospital, doctor
    timestamp: datetime = Field(default_factory=datetime.now)
    emergency_id: Optional[str] = None
    payload: Dict[str, Any] = Field(default_factory=dict)
    requires_response: bool = False
    priority: int = Field(default=5, ge=1, le=10)  # 1=highest
    
    def to_json(self) -> str:
        """Serialize to JSON for transmission."""
        import json
        return json.dumps(self.model_dump(), default=str)
    
    @classmethod
    def from_json(cls, json_str: str) -> "GoldenHourMessage":
        """Deserialize from JSON."""
        import json
        data = json.loads(json_str)
        return cls(**data)


# ===========================================
# Assignment Models
# ===========================================

class DispatchAssignment(BaseModel):
    """Assignment of resources to an emergency."""
    emergency_id: str
    ambulance_id: str
    ambulance_eta: float  # minutes
    hospital_id: str
    hospital_name: str
    hospital_distance: float  # km
    specialists: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.now)
    notes: Optional[str] = None
