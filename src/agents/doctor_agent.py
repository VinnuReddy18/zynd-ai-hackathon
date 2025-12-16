"""
Golden Hour Response - Doctor/Specialist Agent
Medical specialist providing remote guidance and in-hospital care.
"""

from typing import Optional, List, Dict
from datetime import datetime
from langchain_core.tools import tool

from .base_agent import HealthcareAgent
from ..config import AgentType, MessageType
from ..models import Location, AgentStatus, GoldenHourMessage, DoctorInfo
from ..utils import print_doctor, print_success


class DoctorAgent(HealthcareAgent):
    """Doctor/Specialist agent for emergency consultations."""
    
    def __init__(self, agent_id: str, name: str, specialty: str,
                 hospital_id: Optional[str] = None, location: Optional[Location] = None):
        super().__init__(
            AgentType.DOCTOR, agent_id, f"Dr. {name}",
            capabilities=[specialty, "remote_consultation", "treatment_planning"],
            location=location,
            system_prompt=f"You are Dr. {name}, a {specialty} specialist in the Golden Hour network. "
                         "Provide expert guidance for emergency patients during transport and treatment."
        )
        self.specialty = specialty
        self.hospital_id = hospital_id
        self.current_consultations: Dict[str, Dict] = {}
    
    def _setup_tools(self):
        @tool
        def update_availability(available: bool) -> str:
            """Update availability status."""
            self.status = AgentStatus.AVAILABLE if available else AgentStatus.BUSY
            return f"Status: {self.status.value}"
        
        @tool
        def provide_guidance(emergency_id: str, instruction: str) -> str:
            """Provide treatment guidance to ambulance crew."""
            self.send_message(MessageType.GUIDANCE, {"instruction": instruction},
                            emergency_id=emergency_id, priority=2)
            print_doctor(self.agent_id, f"Guidance for {emergency_id}: {instruction[:50]}...")
            return f"Guidance sent for {emergency_id}"
        
        @tool
        def confirm_availability(emergency_id: str) -> str:
            """Confirm availability for an emergency."""
            self.current_consultations[emergency_id] = {"status": "active", "started": datetime.now().isoformat()}
            self.send_message(MessageType.SPECIALIST_CONFIRM, {
                "specialty": self.specialty, "doctor_name": self.name
            }, emergency_id=emergency_id)
            print_doctor(self.agent_id, f"Confirmed for {emergency_id}")
            return f"Confirmed for {emergency_id}"
        
        self.tools = [update_availability, provide_guidance, confirm_availability]
    
    async def _process_message(self, message: GoldenHourMessage):
        if message.type == MessageType.SPECIALIST_PAGE:
            print_doctor(self.agent_id, f"PAGED for {message.emergency_id}")
            if self.status == AgentStatus.AVAILABLE:
                self.current_consultations[message.emergency_id] = {"status": "active"}
                self.send_message(MessageType.SPECIALIST_CONFIRM,
                    {"specialty": self.specialty}, emergency_id=message.emergency_id)
                
        elif message.type == MessageType.VITALS_UPDATE:
            vitals = message.payload.get("vitals", {})
            is_critical = message.payload.get("is_critical", False)
            if is_critical:
                print_doctor(self.agent_id, f"⚠️ CRITICAL vitals for {message.emergency_id}")
    
    def to_info(self) -> DoctorInfo:
        return DoctorInfo(
            id=self.agent_id, name=self.name, specialty=self.specialty,
            status=self.status, hospital_id=self.hospital_id,
            location=self.location, did_identifier=self.did_identifier
        )
