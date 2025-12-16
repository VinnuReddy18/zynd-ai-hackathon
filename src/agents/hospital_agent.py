"""
Golden Hour Response - Hospital Agent
Healthcare facility that receives emergency patients.
"""

import asyncio
from typing import Optional, List, Dict, Any
from datetime import datetime
from langchain_core.tools import tool

from .base_agent import HealthcareAgent
from ..config import AgentType, MessageType
from ..models import (
    EmergencyType, Location, PatientVitals, AgentStatus,
    GoldenHourMessage, HospitalInfo, DoctorInfo
)
from ..utils import print_hospital, print_success, print_warning


class HospitalAgent(HealthcareAgent):
    """Hospital agent for receiving emergency patients."""
    
    def __init__(self, agent_id: str, name: str, location: Location,
                 has_trauma_center: bool = True, has_cardiac_unit: bool = True,
                 has_stroke_unit: bool = False, has_burn_unit: bool = False,
                 has_pediatric_unit: bool = False, initial_er_beds: int = 10,
                 initial_icu_beds: int = 5):
        
        caps = ["emergency_room", "bed_management"]
        if has_trauma_center: caps.append("trauma_care")
        if has_cardiac_unit: caps.append("cardiac_care")
        if has_stroke_unit: caps.append("stroke_care")
        if has_burn_unit: caps.append("burn_care")
        if has_pediatric_unit: caps.append("pediatric_care")
        
        super().__init__(AgentType.HOSPITAL, agent_id, name, caps, location,
            f"You are {name}, a hospital in the Golden Hour network. "
            f"Receive trauma patients, activate teams, coordinate specialists.")
        
        self.has_trauma_center = has_trauma_center
        self.has_cardiac_unit = has_cardiac_unit
        self.has_stroke_unit = has_stroke_unit
        self.has_burn_unit = has_burn_unit
        self.has_pediatric_unit = has_pediatric_unit
        self.er_beds_available = initial_er_beds
        self.icu_beds_available = initial_icu_beds
        self.er_beds_total = initial_er_beds
        self.icu_beds_total = initial_icu_beds
        self.incoming_patients: Dict[str, Dict] = {}
        self.on_call_doctors: Dict[str, DoctorInfo] = {}
        self.trauma_team_activated = False
    
    def _setup_tools(self):
        @tool
        def report_capacity(er_beds: int = None, icu_beds: int = None) -> str:
            """Report bed availability."""
            if er_beds is not None: self.er_beds_available = er_beds
            if icu_beds is not None: self.icu_beds_available = icu_beds
            self.send_message(MessageType.HOSPITAL_RESPONSE, {
                "hospital_id": self.agent_id, "er_beds": self.er_beds_available,
                "icu_beds": self.icu_beds_available
            })
            return f"Capacity: ER={self.er_beds_available}, ICU={self.icu_beds_available}"
        
        @tool
        def prepare_for_patient(emergency_id: str, emergency_type: str,
                               severity: str, eta_minutes: float) -> str:
            """Prepare hospital for incoming patient."""
            self.incoming_patients[emergency_id] = {
                "type": emergency_type, "severity": severity,
                "eta_minutes": eta_minutes, "status": "preparing"
            }
            if severity == "critical":
                self.trauma_team_activated = True
            self.er_beds_available = max(0, self.er_beds_available - 1)
            print_hospital(self.agent_id, f"Preparing for {emergency_id}")
            return f"Prepared for {emergency_type} patient"
        
        @tool
        def confirm_patient_arrival(emergency_id: str) -> str:
            """Confirm patient arrived."""
            if emergency_id in self.incoming_patients:
                self.incoming_patients[emergency_id]["status"] = "arrived"
            self.trauma_team_activated = False
            print_success(f"{self.name}: Patient {emergency_id} received")
            return f"Patient from {emergency_id} received"
        
        @tool
        def get_hospital_status() -> str:
            """Get current status."""
            return f"ER: {self.er_beds_available}/{self.er_beds_total}, ICU: {self.icu_beds_available}/{self.icu_beds_total}"
        
        self.tools = [report_capacity, prepare_for_patient, confirm_patient_arrival, get_hospital_status]
    
    async def _process_message(self, message: GoldenHourMessage):
        msg_type, payload = message.type, message.payload
        
        if msg_type == MessageType.EMERGENCY_ALERT:
            emergency_id = message.emergency_id
            self.incoming_patients[emergency_id] = {
                "type": payload.get("emergency_type"),
                "severity": payload.get("severity"),
                "status": "preparing"
            }
            if payload.get("severity") == "critical":
                self.trauma_team_activated = True
                print_hospital(self.agent_id, "TRAUMA TEAM ACTIVATED")
            self.er_beds_available = max(0, self.er_beds_available - 1)
            print_hospital(self.agent_id, f"Incoming: {payload.get('emergency_type')}")
            
        elif msg_type == MessageType.VITALS_UPDATE:
            vitals = payload.get("vitals", {})
            print_hospital(self.agent_id, f"Vitals: HR={vitals.get('heart_rate')}")
            
        elif msg_type == MessageType.PATIENT_ARRIVED:
            if message.emergency_id in self.incoming_patients:
                self.incoming_patients[message.emergency_id]["status"] = "arrived"
            self.trauma_team_activated = False
            print_success(f"{self.name}: Ambulance arrived")
    
    def register_doctor(self, doctor: DoctorInfo):
        self.on_call_doctors[doctor.id] = doctor
    
    def to_info(self) -> HospitalInfo:
        return HospitalInfo(
            id=self.agent_id, name=self.name, location=self.location,
            status=self.status, has_trauma_center=self.has_trauma_center,
            has_cardiac_unit=self.has_cardiac_unit, has_stroke_unit=self.has_stroke_unit,
            has_burn_unit=self.has_burn_unit, has_pediatric_unit=self.has_pediatric_unit,
            er_beds_available=self.er_beds_available, icu_beds_available=self.icu_beds_available,
            did_identifier=self.did_identifier
        )
