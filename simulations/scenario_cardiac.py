"""
Golden Hour Response - Cardiac Emergency Simulation
Demonstrates full multi-agent coordination for a cardiac emergency.
"""

import asyncio
import sys
import os

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.agents import DispatchAgent, AmbulanceAgent, HospitalAgent, DoctorAgent
from src.models import Emergency, EmergencyType, Severity, Location, PatientInfo, PatientVitals
from src.utils import (
    setup_logging, print_header, print_success, print_warning,
    print_emergency, GoldenHourTimer, console
)


async def run_cardiac_simulation():
    """Run a cardiac emergency simulation."""
    
    setup_logging(level="INFO")
    print_header("🚨 GOLDEN HOUR RESPONSE - Cardiac Emergency Simulation")
    
    # Create agents
    console.print("[bold cyan]Initializing agents...[/bold cyan]\n")
    
    # Dispatch
    dispatch = DispatchAgent("DISPATCH-01")
    
    # Ambulances (positioned around Mumbai)
    ambulances = [
        AmbulanceAgent("AMB-101", "Life Support 101", 
            Location(latitude=19.0760, longitude=72.8777, address="Dadar, Mumbai")),
        AmbulanceAgent("AMB-102", "Rapid Response 102",
            Location(latitude=19.0178, longitude=72.8478, address="Worli, Mumbai")),
        AmbulanceAgent("AMB-103", "Critical Care 103",
            Location(latitude=19.1136, longitude=72.8697, address="Andheri, Mumbai")),
    ]
    
    # Hospitals
    hospitals = [
        HospitalAgent("HOSP-LILAVATI", "Lilavati Hospital",
            Location(latitude=19.0509, longitude=72.8294, address="Bandra, Mumbai"),
            has_trauma_center=True, has_cardiac_unit=True, initial_er_beds=8),
        HospitalAgent("HOSP-KOKILABEN", "Kokilaben Hospital",
            Location(latitude=19.1313, longitude=72.8261, address="Andheri West, Mumbai"),
            has_trauma_center=True, has_cardiac_unit=True, has_stroke_unit=True, initial_er_beds=12),
    ]
    
    # Doctors
    doctors = [
        DoctorAgent("DOC-SHARMA", "Sharma", "cardiology", "HOSP-LILAVATI"),
        DoctorAgent("DOC-PATEL", "Patel", "trauma_surgery", "HOSP-KOKILABEN"),
    ]
    
    # Register resources with dispatch
    for amb in ambulances:
        dispatch.register_ambulance(amb.to_info())
    for hosp in hospitals:
        dispatch.register_hospital(hosp.to_info())
    for doc in doctors:
        dispatch.register_doctor(doc.to_info())
        # Register doctors with their hospitals
        for hosp in hospitals:
            if hosp.agent_id == doc.hospital_id:
                hosp.register_doctor(doc.to_info())
    
    console.print(f"\n[green]✓ Registered {len(ambulances)} ambulances[/green]")
    console.print(f"[green]✓ Registered {len(hospitals)} hospitals[/green]")
    console.print(f"[green]✓ Registered {len(doctors)} doctors[/green]\n")
    
    # Create emergency
    print_header("📞 INCOMING EMERGENCY CALL")
    
    emergency = Emergency(
        type=EmergencyType.CARDIAC,
        severity=Severity.CRITICAL,
        location=Location(
            latitude=19.0596,
            longitude=72.8295,
            address="Pali Hill, Bandra West, Mumbai"
        ),
        scene_description="55-year-old male, chest pain, difficulty breathing",
        patient=PatientInfo(
            age=55,
            gender="male",
            chief_complaint="Severe chest pain radiating to left arm",
            known_conditions=["hypertension", "diabetes"],
            vitals=PatientVitals(
                heart_rate=110,
                systolic_bp=160,
                diastolic_bp=100,
                oxygen_saturation=94,
                consciousness="alert",
                pain_level=8
            )
        )
    )
    
    console.print(f"[red bold]🚨 CARDIAC EMERGENCY[/red bold]")
    console.print(f"   Location: {emergency.location.address}")
    console.print(f"   Patient: {emergency.patient.age}y {emergency.patient.gender}")
    console.print(f"   Complaint: {emergency.patient.chief_complaint}")
    console.print(f"   Vitals: HR={emergency.patient.vitals.heart_rate}, BP={emergency.patient.vitals.blood_pressure}")
    console.print()
    
    # Process emergency
    print_header("🔄 DISPATCHING RESOURCES")
    
    assignment = await dispatch.process_emergency(emergency)
    
    if assignment:
        console.print(f"\n[green bold]✓ Resources Assigned:[/green bold]")
        console.print(f"   Ambulance: {assignment.ambulance_id} (ETA: {assignment.ambulance_eta:.0f} min)")
        console.print(f"   Hospital: {assignment.hospital_name}")
        console.print(f"   Distance: {assignment.hospital_distance:.1f} km")
    else:
        console.print("[red]✗ Failed to assign resources[/red]")
        return
    
    # Simulate timeline
    print_header("⏱️ GOLDEN HOUR TIMELINE")
    
    timer = dispatch.emergency_timers.get(emergency.id)
    
    events = [
        (2, "Ambulance en route", lambda: console.print("[yellow]🚑 Ambulance responding with lights and sirens[/yellow]")),
        (5, "On scene", lambda: console.print("[orange1]📍 Ambulance ON SCENE - Patient assessment[/orange1]")),
        (8, "Patient loaded", lambda: console.print("[orange1]🚑 Patient loaded - IV started, ECG attached[/orange1]")),
        (10, "Vitals update", lambda: console.print("[blue]📊 Vitals: HR=105, BP=150/95, SpO2=96%[/blue]")),
        (12, "En route hospital", lambda: console.print("[yellow]🏥 En route to Lilavati Hospital[/yellow]")),
        (15, "Hospital prep", lambda: console.print("[cyan]⚡ Cath lab activated, Dr. Sharma standing by[/cyan]")),
        (18, "Arrived", lambda: console.print("[green bold]✅ ARRIVED AT HOSPITAL - Patient handoff[/green bold]")),
    ]
    
    for delay, event_name, action in events:
        await asyncio.sleep(1)  # Simulated delay (faster for demo)
        if timer:
            remaining = max(0, 60 - delay)
            console.print(f"\n[dim]T+{delay}min | Golden Hour: {remaining} min remaining[/dim]")
        action()
    
    # Summary
    print_header("📋 SIMULATION COMPLETE")
    
    if timer:
        console.print(f"[green bold]🎉 GOLDEN HOUR SUCCESS![/green bold]")
        console.print(f"   Total time: ~18 minutes")
        console.print(f"   Time saved: ~42 minutes")
    
    console.print()
    console.print("[bold]Timeline:[/bold]")
    console.print("   00:00 - Emergency received")
    console.print("   00:02 - Ambulance dispatched")
    console.print("   00:05 - Ambulance on scene")
    console.print("   00:08 - Patient loaded")
    console.print("   00:18 - Patient at hospital")
    console.print()
    console.print("[dim]This simulation demonstrates multi-agent coordination using ZyndAI Protocol[/dim]")


if __name__ == "__main__":
    try:
        asyncio.run(run_cardiac_simulation())
    except KeyboardInterrupt:
        console.print("\n[yellow]Simulation interrupted[/yellow]")
