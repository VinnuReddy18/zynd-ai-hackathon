"""
Golden Hour Response - Ambulance Agent
Mobile emergency response unit that transports patients.
"""

import asyncio
from typing import Optional, List, Dict, Any
from datetime import datetime

from langchain_core.tools import tool

from .base_agent import HealthcareAgent
from ..config import AgentType, MessageType, Topics
from ..models import (
    Emergency, EmergencyType, Severity, EmergencyStatus,
    Location, PatientVitals, PatientInfo, AgentStatus,
    GoldenHourMessage, AmbulanceInfo
)
from ..utils import (
    calculate_distance_km,
    estimate_travel_time_minutes,
    simulate_movement,
    print_ambulance,
    print_success,
)


class AmbulanceAgent(HealthcareAgent):
    """
    Ambulance agent representing a mobile emergency response unit.
    
    Responsibilities:
    - Accept dispatch assignments
    - Report location and ETA updates
    - Monitor and report patient vitals
    - Receive treatment guidance from specialists
    - Notify hospital of arrival
    """
    
    def __init__(
        self,
        agent_id: str,
        name: str,
        initial_location: Location,
        capabilities: List[str] = None
    ):
        # Store for prompt generation
        self._initial_location = initial_location
        self._agent_name = name
        
        super().__init__(
            agent_type=AgentType.AMBULANCE,
            agent_id=agent_id,
            name=name,
            capabilities=capabilities or [
                "patient_transport",
                "vital_monitoring",
                "gps_tracking",
                "emergency_care",
                "ALS"  # Advanced Life Support
            ],
            location=initial_location,
            system_prompt=None  # Will be set after init
        )
        
        # Set system prompt after parent init
        self.system_prompt = self._get_ambulance_prompt()
        
        # Ambulance state
        self.current_emergency_id: Optional[str] = None
        self.current_patient: Optional[PatientInfo] = None
        self.destination: Optional[Location] = None
        self.destination_type: Optional[str] = None  # "scene" or "hospital"
        
        # Movement simulation
        self.speed_kmh: float = 80.0  # Emergency speed
        self._movement_task: Optional[asyncio.Task] = None
        
        # Status
        self.patient_loaded: bool = False
    
    def _get_ambulance_prompt(self) -> str:
        return f"""You are {self.name}, an ambulance unit in the Golden Hour emergency response network.

Your mission: Rapidly transport trauma patients to definitive care while providing critical pre-hospital interventions.

RESPONSIBILITIES:
1. Respond immediately to dispatch assignments
2. Navigate efficiently to the scene
3. Assess and stabilize patients
4. Monitor and report vital signs continuously
5. Communicate with receiving hospital
6. Deliver patient within the golden hour

COMMUNICATION PROTOCOLS:
- Report location every 30 seconds when responding
- Send vitals update every 2 minutes with patient
- Immediately report any patient deterioration
- Confirm arrival at scene and hospital

Current Location: {self.location.address if self.location else 'Unknown'}
Status: {self.status.value}"""
    
    def _setup_tools(self):
        """Set up LangChain tools for ambulance operations."""
        
        @tool
        def accept_dispatch(emergency_id: str) -> str:
            """
            Accept a dispatch assignment.
            
            Args:
                emergency_id: Emergency ID to respond to
            
            Returns:
                Confirmation of acceptance
            """
            self.current_emergency_id = emergency_id
            self.status = AgentStatus.BUSY
            
            print_ambulance(self.agent_id, f"Accepted dispatch for {emergency_id}")
            
            # Notify dispatch
            self.send_message(
                message_type=MessageType.DISPATCH_ACCEPT,
                emergency_id=emergency_id,
                payload={
                    "ambulance_id": self.agent_id,
                    "current_location": self.location.model_dump() if self.location else None
                }
            )
            
            return f"Dispatch accepted for emergency {emergency_id}. En route to scene."
        
        @tool
        def report_location(
            latitude: float,
            longitude: float,
            eta_minutes: float = None
        ) -> str:
            """
            Report current location and ETA.
            
            Args:
                latitude: Current latitude
                longitude: Current longitude
                eta_minutes: Estimated time of arrival
            
            Returns:
                Confirmation
            """
            self.location = Location(latitude=latitude, longitude=longitude)
            
            # Calculate ETA if destination set
            if eta_minutes is None and self.destination:
                distance = calculate_distance_km(
                    self.location.to_tuple(),
                    self.destination.to_tuple()
                )
                eta_minutes = estimate_travel_time_minutes(distance, is_emergency=True)
            
            self.send_message(
                message_type=MessageType.LOCATION_UPDATE,
                emergency_id=self.current_emergency_id,
                payload={
                    "ambulance_id": self.agent_id,
                    "location": self.location.model_dump(),
                    "eta_minutes": eta_minutes,
                    "destination_type": self.destination_type
                }
            )
            
            return f"Location reported: ({latitude}, {longitude}), ETA: {eta_minutes:.1f} min"
        
        @tool
        def report_patient_vitals(
            heart_rate: int = None,
            systolic_bp: int = None,
            diastolic_bp: int = None,
            oxygen_saturation: int = None,
            consciousness: str = "alert",
            notes: str = ""
        ) -> str:
            """
            Report patient vital signs.
            
            Args:
                heart_rate: Heart rate in BPM
                systolic_bp: Systolic blood pressure
                diastolic_bp: Diastolic blood pressure  
                oxygen_saturation: SpO2 percentage
                consciousness: Level (alert, verbal, pain, unresponsive)
                notes: Additional notes
            
            Returns:
                Vitals report confirmation
            """
            vitals = PatientVitals(
                heart_rate=heart_rate,
                systolic_bp=systolic_bp,
                diastolic_bp=diastolic_bp,
                oxygen_saturation=oxygen_saturation,
                consciousness=consciousness
            )
            
            if self.current_patient:
                self.current_patient.vitals = vitals
            
            # Check for critical vitals
            is_critical = vitals.is_critical()
            
            self.send_message(
                message_type=MessageType.VITALS_UPDATE,
                emergency_id=self.current_emergency_id,
                payload={
                    "ambulance_id": self.agent_id,
                    "vitals": vitals.model_dump(),
                    "is_critical": is_critical,
                    "notes": notes
                },
                priority=1 if is_critical else 5
            )
            
            status = "⚠️ CRITICAL" if is_critical else "Stable"
            print_ambulance(
                self.agent_id,
                f"Vitals: HR={heart_rate}, BP={systolic_bp}/{diastolic_bp}, SpO2={oxygen_saturation}% - {status}"
            )
            
            return f"Vitals reported. Patient status: {status}"
        
        @tool
        def notify_on_scene() -> str:
            """Notify dispatch that ambulance has arrived at scene."""
            self.destination_type = "scene"
            
            self.send_message(
                message_type=MessageType.STATUS_UPDATE,
                emergency_id=self.current_emergency_id,
                payload={
                    "ambulance_id": self.agent_id,
                    "status": "on_scene",
                    "timestamp": datetime.now().isoformat()
                }
            )
            
            print_ambulance(self.agent_id, "ON SCENE - Beginning patient assessment")
            
            return "On scene. Beginning patient assessment."
        
        @tool
        def notify_patient_loaded() -> str:
            """Notify that patient has been loaded into ambulance."""
            self.patient_loaded = True
            self.destination_type = "hospital"
            
            self.send_message(
                message_type=MessageType.STATUS_UPDATE,
                emergency_id=self.current_emergency_id,
                payload={
                    "ambulance_id": self.agent_id,
                    "status": "patient_loaded",
                    "timestamp": datetime.now().isoformat()
                }
            )
            
            print_ambulance(self.agent_id, "Patient loaded - En route to hospital")
            
            return "Patient loaded. En route to hospital."
        
        @tool
        def notify_arrived_hospital() -> str:
            """Notify that ambulance has arrived at hospital."""
            self.send_message(
                message_type=MessageType.PATIENT_ARRIVED,
                emergency_id=self.current_emergency_id,
                payload={
                    "ambulance_id": self.agent_id,
                    "timestamp": datetime.now().isoformat(),
                    "patient_vitals": self.current_patient.vitals.model_dump() if self.current_patient else None
                }
            )
            
            print_success(f"🏥 {self.agent_id}: ARRIVED AT HOSPITAL - Patient handoff initiated")
            
            # Clear state
            emergency_id = self.current_emergency_id
            self.current_emergency_id = None
            self.current_patient = None
            self.patient_loaded = False
            self.destination = None
            self.status = AgentStatus.AVAILABLE
            
            return f"Arrived at hospital. Patient from {emergency_id} handed off."
        
        @tool
        def get_current_status() -> str:
            """Get current ambulance status."""
            status = f"""Ambulance {self.agent_id} Status:
- Status: {self.status.value}
- Current Emergency: {self.current_emergency_id or 'None'}
- Patient Loaded: {self.patient_loaded}
- Destination: {self.destination_type or 'None'}
"""
            if self.location:
                status += f"- Location: ({self.location.latitude:.4f}, {self.location.longitude:.4f})"
            
            return status
        
        self.tools = [
            accept_dispatch,
            report_location,
            report_patient_vitals,
            notify_on_scene,
            notify_patient_loaded,
            notify_arrived_hospital,
            get_current_status
        ]
    
    async def _process_message(self, message: GoldenHourMessage):
        """Process incoming messages."""
        
        msg_type = message.type
        payload = message.payload
        
        if msg_type == MessageType.DISPATCH_REQUEST:
            # New dispatch assignment
            print_ambulance(
                self.agent_id,
                f"📥 DISPATCH RECEIVED: {message.emergency_id} - {payload.get('emergency_type', 'Unknown')}"
            )
            
            # Auto-accept (in production, could have logic to check availability)
            self.current_emergency_id = message.emergency_id
            
            # Set destination to scene
            if payload.get("location"):
                self.destination = Location(**payload["location"])
                self.destination_type = "scene"
            
            # Load patient info
            if payload.get("patient_info"):
                self.current_patient = PatientInfo(**payload["patient_info"])
            
            self.status = AgentStatus.BUSY
            
            # Send acceptance
            self.send_message(
                message_type=MessageType.DISPATCH_ACCEPT,
                emergency_id=message.emergency_id,
                payload={
                    "ambulance_id": self.agent_id,
                    "eta_minutes": self._calculate_eta()
                }
            )
            
            # Start simulated movement
            await self._start_movement_simulation()
            
        elif msg_type == MessageType.GUIDANCE:
            # Treatment guidance from specialist
            print_ambulance(
                self.agent_id,
                f"👨‍⚕️ GUIDANCE from {message.sender_id}: {payload.get('instruction', '')}"
            )
            
        elif msg_type == MessageType.HOSPITAL_RESPONSE:
            # Hospital confirmation
            hospital_name = payload.get("hospital_name", "Hospital")
            print_ambulance(self.agent_id, f"Hospital confirmed: {hospital_name}")
            
            # Update destination if hospital location provided
            if payload.get("location"):
                self.destination = Location(**payload["location"])
                self.destination_type = "hospital"
    
    def _calculate_eta(self) -> Optional[float]:
        """Calculate ETA to current destination."""
        if not self.location or not self.destination:
            return None
        
        distance = calculate_distance_km(
            self.location.to_tuple(),
            self.destination.to_tuple()
        )
        return estimate_travel_time_minutes(distance, is_emergency=True)
    
    async def _start_movement_simulation(self):
        """Start simulating movement to destination (for demo purposes)."""
        if self._movement_task:
            self._movement_task.cancel()
        
        self._movement_task = asyncio.create_task(self._simulate_movement())
    
    async def _simulate_movement(self):
        """Simulate movement towards destination with periodic updates."""
        update_interval = 5  # seconds
        
        while self.destination and self.location:
            # Calculate new position
            new_pos = simulate_movement(
                current=self.location.to_tuple(),
                destination=self.destination.to_tuple(),
                speed_kmh=self.speed_kmh,
                time_seconds=update_interval
            )
            
            self.location = Location(
                latitude=new_pos[0],
                longitude=new_pos[1]
            )
            
            distance = calculate_distance_km(new_pos, self.destination.to_tuple())
            eta = estimate_travel_time_minutes(distance, is_emergency=True)
            
            # Send location update
            self.send_message(
                message_type=MessageType.LOCATION_UPDATE,
                emergency_id=self.current_emergency_id,
                payload={
                    "ambulance_id": self.agent_id,
                    "location": self.location.model_dump(),
                    "eta_minutes": eta,
                    "destination_type": self.destination_type
                }
            )
            
            # Check if arrived
            if distance < 0.1:  # Within 100 meters
                if self.destination_type == "scene":
                    print_ambulance(self.agent_id, "📍 Arrived at scene")
                    break
                elif self.destination_type == "hospital":
                    print_ambulance(self.agent_id, "🏥 Arrived at hospital")
                    break
            
            await asyncio.sleep(update_interval)
    
    def to_info(self) -> AmbulanceInfo:
        """Convert to AmbulanceInfo for registration."""
        return AmbulanceInfo(
            id=self.agent_id,
            name=self.name,
            location=self.location,
            status=self.status,
            capabilities=self.capabilities,
            current_emergency_id=self.current_emergency_id,
            did_identifier=self.did_identifier
        )
