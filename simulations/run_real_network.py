"""
Golden Hour Response - Real Network Simulation
Runs agents connected to the actual ZyndAI network using your credentials.
"""

import asyncio
import sys
import os
from dotenv import load_dotenv

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.agents import DispatchAgent, AmbulanceAgent, HospitalAgent, DoctorAgent
from src.models import Emergency, EmergencyType, Severity, Location, PatientInfo, PatientVitals
from src.utils import setup_logging, print_header, print_success, print_warning, console

# Load environment variables
load_dotenv()


async def run_single_agent(agent_type: str):
    """
    Run a single agent connected to the real ZyndAI network.
    
    Usage:
        python simulations/run_real_network.py dispatch
        python simulations/run_real_network.py ambulance
        python simulations/run_real_network.py hospital
        python simulations/run_real_network.py doctor
    """
    setup_logging(level="INFO")
    
    if agent_type == "dispatch":
        agent = DispatchAgent("DISPATCH-01")
        console.print("[bold cyan]Starting Dispatch Coordinator...[/bold cyan]")
        
    elif agent_type == "ambulance":
        agent = AmbulanceAgent(
            agent_id="AMB-101",
            name="Life Support 101",
            initial_location=Location(latitude=19.0760, longitude=72.8777, address="Dadar, Mumbai")
        )
        console.print("[bold cyan]Starting Ambulance Agent...[/bold cyan]")
        
    elif agent_type == "hospital":
        agent = HospitalAgent(
            agent_id="HOSP-LILAVATI",
            name="Lilavati Hospital",
            location=Location(latitude=19.0509, longitude=72.8294, address="Bandra, Mumbai"),
            has_trauma_center=True,
            has_cardiac_unit=True
        )
        console.print("[bold cyan]Starting Hospital Agent...[/bold cyan]")
        
    elif agent_type == "doctor":
        agent = DoctorAgent(
            agent_id="DOC-SHARMA",
            name="Sharma",
            specialty="cardiology"
        )
        console.print("[bold cyan]Starting Doctor Agent...[/bold cyan]")
        
    else:
        console.print(f"[red]Unknown agent type: {agent_type}[/red]")
        console.print("Usage: python run_real_network.py [dispatch|ambulance|hospital|doctor]")
        return
    
    # Start agent and connect to ZyndAI network
    print_header(f"🔌 Connecting {agent.name} to ZyndAI Network")
    
    success = await agent.start()
    
    if success:
        console.print(f"\n[green]✓ Agent connected successfully![/green]")
        console.print(f"[dim]DID: {agent.did_identifier}[/dim]")
        console.print(f"\n[yellow]Agent is now listening for messages...[/yellow]")
        console.print(f"[dim]Press Ctrl+C to stop[/dim]\n")
        
        try:
            # Keep agent running
            while True:
                await asyncio.sleep(1)
        except KeyboardInterrupt:
            console.print("\n[yellow]Shutting down...[/yellow]")
            await agent.stop()
    else:
        console.print(f"[red]✗ Failed to connect agent[/red]")
        console.print("[yellow]Check your credentials and .env file[/yellow]")


async def run_full_network():
    """
    Run all 4 agents simultaneously connected to ZyndAI network.
    
    This demonstrates the full multi-agent system working together.
    """
    setup_logging(level="INFO")
    print_header("🌐 Golden Hour - Full Network Mode")
    
    console.print("[bold]Starting all agents and connecting to ZyndAI...[/bold]\n")
    
    # Create all agents
    dispatch = DispatchAgent("DISPATCH-01")
    
    ambulance = AmbulanceAgent(
        agent_id="AMB-101",
        name="Life Support 101",
        initial_location=Location(latitude=19.0760, longitude=72.8777, address="Dadar, Mumbai")
    )
    
    hospital = HospitalAgent(
        agent_id="HOSP-LILAVATI",
        name="Lilavati Hospital",
        location=Location(latitude=19.0509, longitude=72.8294, address="Bandra, Mumbai"),
        has_trauma_center=True,
        has_cardiac_unit=True
    )
    
    doctor = DoctorAgent(
        agent_id="DOC-SHARMA",
        name="Sharma",
        specialty="cardiology"
    )
    
    agents = [dispatch, ambulance, hospital, doctor]
    
    # Start all agents
    console.print("[cyan]Connecting agents to ZyndAI network...[/cyan]\n")
    
    results = await asyncio.gather(
        dispatch.start(),
        ambulance.start(),
        hospital.start(),
        doctor.start(),
        return_exceptions=True
    )
    
    # Check results
    connected = 0
    for agent, result in zip(agents, results):
        if result is True:
            console.print(f"[green]✓ {agent.name} connected[/green]")
            if agent.did_identifier:
                console.print(f"  [dim]DID: {agent.did_identifier[:50]}...[/dim]")
            connected += 1
        else:
            console.print(f"[yellow]⚠ {agent.name} running in offline mode[/yellow]")
    
    console.print(f"\n[bold]{connected}/{len(agents)} agents connected to network[/bold]")
    
    if connected == 0:
        console.print("\n[yellow]No agents connected to ZyndAI. Running in simulation mode.[/yellow]")
        console.print("[dim]This could be because:[/dim]")
        console.print("[dim]  - Credential files not found in credentials/ folder[/dim]")
        console.print("[dim]  - Agent seeds not set in .env file[/dim]")
        console.print("[dim]  - Network connectivity issues[/dim]")
    
    # Register resources with dispatch (for simulation)
    dispatch.register_ambulance(ambulance.to_info())
    dispatch.register_hospital(hospital.to_info())
    dispatch.register_doctor(doctor.to_info())
    
    console.print("\n[bold cyan]Network ready! Agents can now discover and message each other.[/bold cyan]")
    console.print("\n[dim]Options:[/dim]")
    console.print("[dim]  1. Press Enter to trigger a test emergency[/dim]")
    console.print("[dim]  2. Press Ctrl+C to exit[/dim]\n")
    
    try:
        # Wait for user input
        await asyncio.get_event_loop().run_in_executor(None, input)
        
        # Trigger an emergency
        console.print("\n[bold red]🚨 TRIGGERING TEST EMERGENCY...[/bold red]\n")
        
        emergency = Emergency(
            type=EmergencyType.CARDIAC,
            severity=Severity.CRITICAL,
            location=Location(
                latitude=19.0596,
                longitude=72.8295,
                address="Pali Hill, Bandra West, Mumbai"
            ),
            scene_description="Test emergency - chest pain reported",
            patient=PatientInfo(
                age=55,
                gender="male",
                chief_complaint="Chest pain",
                vitals=PatientVitals(heart_rate=110, systolic_bp=160, diastolic_bp=100, oxygen_saturation=94)
            )
        )
        
        assignment = await dispatch.process_emergency(emergency)
        
        if assignment:
            console.print(f"\n[green]✓ Emergency processed successfully![/green]")
            console.print(f"  Ambulance: {assignment.ambulance_id}")
            console.print(f"  Hospital: {assignment.hospital_name}")
        
        # Keep running
        console.print("\n[dim]Press Ctrl+C to exit[/dim]")
        while True:
            await asyncio.sleep(1)
            
    except KeyboardInterrupt:
        console.print("\n[yellow]Shutting down all agents...[/yellow]")
        for agent in agents:
            await agent.stop()
        console.print("[green]All agents stopped.[/green]")


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Run Golden Hour agents on real ZyndAI network")
    parser.add_argument(
        "agent_type",
        nargs="?",
        choices=["dispatch", "ambulance", "hospital", "doctor", "all"],
        default="all",
        help="Which agent to run (default: all)"
    )
    
    args = parser.parse_args()
    
    if args.agent_type == "all":
        asyncio.run(run_full_network())
    else:
        asyncio.run(run_single_agent(args.agent_type))


if __name__ == "__main__":
    main()
