"""
Golden Hour Response - Dispatch Coordinator Agent
Central coordinator that receives emergencies and orchestrates the entire response.
"""

import asyncio
from typing import Optional, List, Dict, Any
from datetime import datetime

from langchain_core.tools import tool

from .base_agent import HealthcareAgent
from ..config import AgentType, MessageType, Topics
from ..models import (
    Emergency, EmergencyType, Severity, EmergencyStatus,
    Location, PatientInfo, PatientVitals,
    AmbulanceInfo, HospitalInfo, DoctorInfo,
    GoldenHourMessage, DispatchAssignment, AgentStatus
)
from ..utils import (
    calculate_distance_km,
    estimate_travel_time_minutes,
    find_nearest,
    GoldenHourTimer,
    print_dispatch,
    print_emergency,
    print_success,
    print_warning,
)


class DispatchAgent(HealthcareAgent):
    """
    Central dispatch coordinator for the Golden Hour emergency response system.
    
    Responsibilities:
    - Receive and process emergency calls
    - Find and assign nearest available ambulances
    - Match hospitals based on capability and capacity
    - Page specialists
    - Track golden hour timeline
    - Coordinate all agent communication
    """
    
    def __init__(self, agent_id: str = "DISPATCH-01"):
        super().__init__(
            agent_type=AgentType.DISPATCH,
            agent_id=agent_id,
            name="Golden Hour Central Dispatch",
            capabilities=[
                "emergency_dispatch",
                "agent_coordination", 
                "resource_optimization",
                "timeline_monitoring",
                "hospital_matching",
                "specialist_paging"
            ],
            system_prompt=self._get_dispatch_prompt()
        )
        
        # Active emergencies
        self.active_emergencies: Dict[str, Emergency] = {}
        self.emergency_timers: Dict[str, GoldenHourTimer] = {}
        
        # Known resources (discovered or registered)
        self.ambulances: Dict[str, AmbulanceInfo] = {}
        self.hospitals: Dict[str, HospitalInfo] = {}
        self.doctors: Dict[str, DoctorInfo] = {}
        
        # Assignments
        self.assignments: Dict[str, DispatchAssignment] = {}
    
    def _get_dispatch_prompt(self) -> str:
        return """You are the Golden Hour Central Dispatch Coordinator, the brain of an emergency medical response network.

Your mission: Ensure every trauma patient reaches definitive care within the critical 60-minute "golden hour" window.

RESPONSIBILITIES:
1. Process incoming emergency calls and assess severity
2. Identify the nearest available ambulance and dispatch immediately
3. Match hospitals based on patient needs and capacity
4. Page required specialists
5. Monitor timeline and escalate if golden hour is at risk

DECISION MAKING PRIORITIES:
1. Patient survival is paramount - always err on the side of over-response
2. Time is critical - make decisions quickly with available information
3. Match capabilities - cardiac patients need cardiac centers, trauma needs trauma centers
4. Consider travel time - nearest isn't always best if they lack capability
5. Communicate clearly - all agents need precise, actionable information

When responding, be decisive and action-oriented. Every second counts."""
    
    def _setup_tools(self):
        """Set up LangChain tools for dispatch operations."""
        
        @tool
        def create_emergency(
            emergency_type: str,
            severity: str,
            latitude: float,
            longitude: float,
            patient_age: int = None,
            chief_complaint: str = "",
            scene_description: str = ""
        ) -> str:
            """
            Create a new emergency case.
            
            Args:
                emergency_type: Type of emergency (cardiac, trauma, stroke, respiratory, other)
                severity: Severity level (critical, severe, moderate, minor)
                latitude: Location latitude
                longitude: Location longitude
                patient_age: Patient age if known
                chief_complaint: Main patient complaint
                scene_description: Description of the scene
            
            Returns:
                Emergency ID if created successfully
            """
            try:
                emergency = Emergency(
                    type=EmergencyType(emergency_type.lower()),
                    severity=Severity(severity.lower()),
                    location=Location(latitude=latitude, longitude=longitude),
                    scene_description=scene_description,
                    patient=PatientInfo(
                        age=patient_age,
                        chief_complaint=chief_complaint
                    )
                )
                
                self.active_emergencies[emergency.id] = emergency
                
                # Start golden hour timer
                timer = GoldenHourTimer(
                    emergency_id=emergency.id,
                    on_critical=self._on_golden_hour_critical,
                    on_expired=self._on_golden_hour_expired
                )
                self.emergency_timers[emergency.id] = timer
                
                emergency.add_timeline_event("Emergency created by dispatch")
                
                print_emergency(emergency.id, f"NEW {emergency.type.value.upper()} emergency - {emergency.severity.value}")
                
                return f"Emergency {emergency.id} created. Golden hour countdown started."
                
            except Exception as e:
                return f"Error creating emergency: {str(e)}"
        
        @tool
        def find_ambulances(
            latitude: float,
            longitude: float,
            max_distance_km: float = 50.0
        ) -> str:
            """
            Find available ambulances near a location.
            
            Args:
                latitude: Search center latitude
                longitude: Search center longitude
                max_distance_km: Maximum distance in kilometers
            
            Returns:
                List of available ambulances with distances
            """
            target = (latitude, longitude)
            
            # Search via ZyndAI for ambulance agents
            if self.zynd_agent:
                agents = self.discover_agents(
                    capabilities=["patient_transport", "emergency_care"],
                    match_score_gte=0.6
                )
                
                for agent in agents:
                    # Register discovered ambulances
                    if agent.get('didIdentifier') not in self.ambulances:
                        # Would need location from agent - for now use mock
                        pass
            
            # Find from registered ambulances
            available = []
            for amb_id, amb in self.ambulances.items():
                if amb.status.value == "available":
                    distance = calculate_distance_km(target, amb.location.to_tuple())
                    if distance <= max_distance_km:
                        eta = estimate_travel_time_minutes(distance, is_emergency=True)
                        available.append({
                            "id": amb_id,
                            "name": amb.name,
                            "distance_km": round(distance, 1),
                            "eta_minutes": round(eta, 1)
                        })
            
            available.sort(key=lambda x: x["distance_km"])
            
            if not available:
                return "No available ambulances found in range"
            
            result = "Available ambulances:\n"
            for amb in available:
                result += f"- {amb['name']} ({amb['id']}): {amb['distance_km']}km, ETA {amb['eta_minutes']}min\n"
            
            return result
        
        @tool
        def dispatch_ambulance(
            emergency_id: str,
            ambulance_id: str
        ) -> str:
            """
            Dispatch an ambulance to an emergency.
            
            Args:
                emergency_id: Emergency to dispatch to
                ambulance_id: Ambulance to dispatch
            
            Returns:
                Confirmation of dispatch
            """
            if emergency_id not in self.active_emergencies:
                return f"Emergency {emergency_id} not found"
            
            if ambulance_id not in self.ambulances:
                return f"Ambulance {ambulance_id} not found"
            
            emergency = self.active_emergencies[emergency_id]
            ambulance = self.ambulances[ambulance_id]
            
            # Update statuses
            ambulance.status = "busy"
            ambulance.current_emergency_id = emergency_id
            emergency.assigned_ambulance_id = ambulance_id
            emergency.status = EmergencyStatus.AMBULANCE_ASSIGNED
            
            # Calculate ETA
            distance = calculate_distance_km(
                ambulance.location.to_tuple(),
                emergency.location.to_tuple()
            )
            eta = estimate_travel_time_minutes(distance, is_emergency=True)
            ambulance.eta_minutes = eta
            
            emergency.add_timeline_event(
                "Ambulance dispatched",
                {"ambulance_id": ambulance_id, "eta_minutes": eta}
            )
            
            # Send dispatch message via ZyndAI
            if ambulance.did_identifier:
                self._send_dispatch_to_ambulance(emergency, ambulance)
            
            print_dispatch(f"Dispatched {ambulance.name} to {emergency_id} - ETA {eta:.0f} min")
            
            return f"Ambulance {ambulance_id} dispatched to {emergency_id}. ETA: {eta:.0f} minutes"
        
        @tool
        def find_hospitals(
            emergency_type: str,
            latitude: float,
            longitude: float,
            severity: str = "severe"
        ) -> str:
            """
            Find suitable hospitals for an emergency type.
            
            Args:
                emergency_type: Type of emergency (cardiac, trauma, stroke, etc.)
                latitude: Emergency location latitude
                longitude: Emergency location longitude
                severity: Severity level
            
            Returns:
                List of suitable hospitals
            """
            target = (latitude, longitude)
            etype = EmergencyType(emergency_type.lower())
            
            suitable = []
            for hosp_id, hosp in self.hospitals.items():
                if hosp.supports_emergency_type(etype) and hosp.er_beds_available > 0:
                    distance = calculate_distance_km(target, hosp.location.to_tuple())
                    travel_time = estimate_travel_time_minutes(distance, is_emergency=True)
                    
                    suitable.append({
                        "id": hosp_id,
                        "name": hosp.name,
                        "distance_km": round(distance, 1),
                        "travel_minutes": round(travel_time, 1),
                        "er_beds": hosp.er_beds_available,
                        "icu_beds": hosp.icu_beds_available
                    })
            
            suitable.sort(key=lambda x: x["travel_minutes"])
            
            if not suitable:
                return f"No suitable hospitals found for {emergency_type}"
            
            result = f"Suitable hospitals for {emergency_type}:\n"
            for h in suitable[:5]:
                result += f"- {h['name']}: {h['travel_minutes']}min, ER beds: {h['er_beds']}, ICU: {h['icu_beds']}\n"
            
            return result
        
        @tool
        def assign_hospital(
            emergency_id: str,
            hospital_id: str
        ) -> str:
            """
            Assign a hospital to receive the patient.
            
            Args:
                emergency_id: Emergency ID
                hospital_id: Hospital to assign
            
            Returns:
                Confirmation
            """
            if emergency_id not in self.active_emergencies:
                return f"Emergency {emergency_id} not found"
            
            if hospital_id not in self.hospitals:
                return f"Hospital {hospital_id} not found"
            
            emergency = self.active_emergencies[emergency_id]
            hospital = self.hospitals[hospital_id]
            
            emergency.assigned_hospital_id = hospital_id
            
            emergency.add_timeline_event(
                "Hospital assigned",
                {"hospital_id": hospital_id, "hospital_name": hospital.name}
            )
            
            # Alert hospital via ZyndAI
            if hospital.did_identifier:
                self._alert_hospital(emergency, hospital)
            
            print_dispatch(f"Assigned {hospital.name} to receive patient from {emergency_id}")
            
            return f"Hospital {hospital.name} assigned to {emergency_id}"
        
        @tool
        def get_emergency_status(emergency_id: str) -> str:
            """
            Get current status of an emergency.
            
            Args:
                emergency_id: Emergency to check
            
            Returns:
                Current status including golden hour remaining
            """
            if emergency_id not in self.active_emergencies:
                return f"Emergency {emergency_id} not found"
            
            emergency = self.active_emergencies[emergency_id]
            timer = self.emergency_timers.get(emergency_id)
            
            status = f"""Emergency {emergency_id} Status:
- Type: {emergency.type.value}
- Severity: {emergency.severity.value}
- Status: {emergency.status.value}
- Ambulance: {emergency.assigned_ambulance_id or 'Not assigned'}
- Hospital: {emergency.assigned_hospital_id or 'Not assigned'}
"""
            if timer:
                status += f"- Golden Hour: {timer.format_remaining()} remaining ({timer.status_emoji})"
            
            return status
        
        self.tools = [
            create_emergency,
            find_ambulances,
            dispatch_ambulance,
            find_hospitals,
            assign_hospital,
            get_emergency_status
        ]
    
    async def _process_message(self, message: GoldenHourMessage):
        """Process incoming messages from other agents."""
        
        msg_type = message.type
        payload = message.payload
        sender = message.sender_id
        
        if msg_type == MessageType.LOCATION_UPDATE:
            # Ambulance location update
            ambulance_id = payload.get("ambulance_id")
            if ambulance_id in self.ambulances:
                self.ambulances[ambulance_id].location = Location(**payload.get("location", {}))
                self.ambulances[ambulance_id].eta_minutes = payload.get("eta_minutes")
                
        elif msg_type == MessageType.VITALS_UPDATE:
            # Patient vitals from ambulance
            emergency_id = message.emergency_id
            if emergency_id in self.active_emergencies:
                emergency = self.active_emergencies[emergency_id]
                emergency.patient.vitals = PatientVitals(**payload.get("vitals", {}))
                emergency.add_timeline_event("Vitals updated", payload.get("vitals"))
                
                # Forward to hospital if assigned
                if emergency.assigned_hospital_id:
                    self._forward_vitals_to_hospital(emergency)
                    
        elif msg_type == MessageType.DISPATCH_ACCEPT:
            # Ambulance accepted dispatch
            emergency_id = message.emergency_id
            if emergency_id in self.active_emergencies:
                self.active_emergencies[emergency_id].status = EmergencyStatus.AMBULANCE_EN_ROUTE
                self.active_emergencies[emergency_id].add_timeline_event("Ambulance en route")
                print_dispatch(f"Ambulance {sender} en route to {emergency_id}")
                
        elif msg_type == MessageType.PATIENT_ARRIVED:
            # Patient arrived at hospital
            emergency_id = message.emergency_id
            if emergency_id in self.active_emergencies:
                emergency = self.active_emergencies[emergency_id]
                emergency.status = EmergencyStatus.ARRIVED
                emergency.add_timeline_event("Patient arrived at hospital")
                
                timer = self.emergency_timers.get(emergency_id)
                if timer and not timer.is_expired:
                    print_success(f"🎉 {emergency_id}: Patient arrived within golden hour! ({timer.format_remaining()} remaining)")
                else:
                    print_warning(f"⚠️ {emergency_id}: Patient arrived but golden hour expired")
                    
        elif msg_type == MessageType.HOSPITAL_RESPONSE:
            # Hospital capacity update
            hospital_id = payload.get("hospital_id")
            if hospital_id in self.hospitals:
                self.hospitals[hospital_id].er_beds_available = payload.get("er_beds", 0)
                self.hospitals[hospital_id].icu_beds_available = payload.get("icu_beds", 0)
                
        elif msg_type == MessageType.SPECIALIST_CONFIRM:
            # Specialist confirmed availability
            emergency_id = message.emergency_id
            doctor_id = sender
            if emergency_id in self.active_emergencies:
                self.active_emergencies[emergency_id].assigned_specialists.append(doctor_id)
                self.active_emergencies[emergency_id].add_timeline_event(
                    "Specialist confirmed",
                    {"doctor_id": doctor_id, "specialty": payload.get("specialty")}
                )
    
    def _send_dispatch_to_ambulance(self, emergency: Emergency, ambulance: AmbulanceInfo):
        """Send dispatch request to ambulance via ZyndAI."""
        # Connect to ambulance agent
        if ambulance.did_identifier:
            agent_info = {"didIdentifier": ambulance.did_identifier}
            if self.connect_to_agent(agent_info):
                self.send_message(
                    message_type=MessageType.DISPATCH_REQUEST,
                    emergency_id=emergency.id,
                    payload={
                        "emergency_type": emergency.type.value,
                        "severity": emergency.severity.value,
                        "location": emergency.location.model_dump(),
                        "patient_info": emergency.patient.model_dump(),
                        "scene_description": emergency.scene_description
                    },
                    priority=1 if emergency.severity == Severity.CRITICAL else 3
                )
    
    def _alert_hospital(self, emergency: Emergency, hospital: HospitalInfo):
        """Alert hospital of incoming patient."""
        if hospital.did_identifier:
            agent_info = {"didIdentifier": hospital.did_identifier}
            if self.connect_to_agent(agent_info):
                self.send_message(
                    message_type=MessageType.EMERGENCY_ALERT,
                    emergency_id=emergency.id,
                    payload={
                        "emergency_type": emergency.type.value,
                        "severity": emergency.severity.value,
                        "patient_info": emergency.patient.model_dump(),
                        "ambulance_id": emergency.assigned_ambulance_id,
                        "eta_minutes": self.ambulances.get(emergency.assigned_ambulance_id, {}).eta_minutes
                    },
                    priority=1,
                    requires_response=True
                )
    
    def _forward_vitals_to_hospital(self, emergency: Emergency):
        """Forward patient vitals to assigned hospital."""
        hospital = self.hospitals.get(emergency.assigned_hospital_id)
        if hospital and hospital.did_identifier:
            agent_info = {"didIdentifier": hospital.did_identifier}
            if self.connect_to_agent(agent_info):
                self.send_message(
                    message_type=MessageType.VITALS_UPDATE,
                    emergency_id=emergency.id,
                    payload={
                        "patient_id": emergency.patient.id,
                        "vitals": emergency.patient.vitals.model_dump()
                    }
                )
    
    def _on_golden_hour_critical(self, timer: GoldenHourTimer):
        """Callback when golden hour enters critical phase."""
        emergency_id = timer.emergency_id
        print_warning(f"🚨 CRITICAL: {emergency_id} - Only {timer.format_remaining()} remaining!")
        
        # Broadcast escalation
        self.broadcast(
            message_type=MessageType.STATUS_UPDATE,
            topic=Topics.BROADCASTS,
            emergency_id=emergency_id,
            payload={
                "status": "CRITICAL",
                "minutes_remaining": timer.remaining_minutes,
                "message": "Golden hour critical - expedite all processes"
            }
        )
    
    def _on_golden_hour_expired(self, timer: GoldenHourTimer):
        """Callback when golden hour expires."""
        emergency_id = timer.emergency_id
        print_warning(f"💀 EXPIRED: {emergency_id} golden hour has passed!")
        
        if emergency_id in self.active_emergencies:
            self.active_emergencies[emergency_id].status = EmergencyStatus.FAILED
    
    # Public methods for simulation/testing
    
    def register_ambulance(self, ambulance: AmbulanceInfo):
        """Register an ambulance with the dispatch system."""
        self.ambulances[ambulance.id] = ambulance
        print_dispatch(f"Registered ambulance: {ambulance.name} ({ambulance.id})")
    
    def register_hospital(self, hospital: HospitalInfo):
        """Register a hospital with the dispatch system."""
        self.hospitals[hospital.id] = hospital
        print_dispatch(f"Registered hospital: {hospital.name} ({hospital.id})")
    
    def register_doctor(self, doctor: DoctorInfo):
        """Register a doctor with the dispatch system."""
        self.doctors[doctor.id] = doctor
        print_dispatch(f"Registered doctor: Dr. {doctor.name} - {doctor.specialty}")
    
    async def process_emergency(self, emergency: Emergency) -> DispatchAssignment:
        """
        Full emergency processing workflow.
        
        Args:
            emergency: Emergency to process
        
        Returns:
            Assignment result
        """
        self.active_emergencies[emergency.id] = emergency
        
        # Start timer
        timer = GoldenHourTimer(
            emergency_id=emergency.id,
            on_critical=self._on_golden_hour_critical,
            on_expired=self._on_golden_hour_expired
        )
        self.emergency_timers[emergency.id] = timer
        asyncio.create_task(timer.monitor_async())
        
        print_emergency(emergency.id, f"Processing {emergency.type.value} emergency")
        
        # Find nearest ambulance
        ambulance_candidates = []
        for amb_id, amb in self.ambulances.items():
            if amb.status == AgentStatus.AVAILABLE:
                distance = calculate_distance_km(
                    emergency.location.to_tuple(),
                    amb.location.to_tuple()
                )
                eta = estimate_travel_time_minutes(distance, is_emergency=True)
                ambulance_candidates.append((amb_id, amb, distance, eta))
        
        ambulance_candidates.sort(key=lambda x: x[3])  # Sort by ETA
        
        if not ambulance_candidates:
            print_warning(f"No available ambulances for {emergency.id}")
            return None
        
        # Assign nearest ambulance
        amb_id, ambulance, amb_distance, amb_eta = ambulance_candidates[0]
        ambulance.status = AgentStatus.BUSY
        ambulance.current_emergency_id = emergency.id
        emergency.assigned_ambulance_id = amb_id
        emergency.status = EmergencyStatus.AMBULANCE_ASSIGNED
        
        # Find suitable hospital
        hospital_candidates = []
        for hosp_id, hosp in self.hospitals.items():
            if hosp.supports_emergency_type(emergency.type) and hosp.er_beds_available > 0:
                distance = calculate_distance_km(
                    emergency.location.to_tuple(),
                    hosp.location.to_tuple()
                )
                hospital_candidates.append((hosp_id, hosp, distance))
        
        hospital_candidates.sort(key=lambda x: x[2])
        
        if not hospital_candidates:
            print_warning(f"No suitable hospitals for {emergency.id}")
            return None
        
        # Assign best hospital
        hosp_id, hospital, hosp_distance = hospital_candidates[0]
        emergency.assigned_hospital_id = hosp_id
        
        # Create assignment
        assignment = DispatchAssignment(
            emergency_id=emergency.id,
            ambulance_id=amb_id,
            ambulance_eta=amb_eta,
            hospital_id=hosp_id,
            hospital_name=hospital.name,
            hospital_distance=hosp_distance
        )
        
        self.assignments[emergency.id] = assignment
        
        emergency.add_timeline_event("Resources assigned", assignment.model_dump())
        
        print_dispatch(
            f"Assigned {ambulance.name} (ETA {amb_eta:.0f}min) → {hospital.name}"
        )
        
        return assignment
    
    def get_dashboard_data(self) -> Dict:
        """Get data for dashboard display."""
        return {
            "active_emergencies": [
                {
                    **e.model_dump(),
                    "timer": self.emergency_timers[e.id].get_status_dict() if e.id in self.emergency_timers else None
                }
                for e in self.active_emergencies.values()
            ],
            "ambulances": [a.model_dump() for a in self.ambulances.values()],
            "hospitals": [h.model_dump() for h in self.hospitals.values()],
            "doctors": [d.model_dump() for d in self.doctors.values()],
            "assignments": [a.model_dump() for a in self.assignments.values()]
        }
