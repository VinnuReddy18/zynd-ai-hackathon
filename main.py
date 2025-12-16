"""
Golden Hour Response - Main Entry Point
Run individual agents or the full simulation.
"""

import asyncio
import argparse
import sys
import os
from dotenv import load_dotenv

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.agents import DispatchAgent, AmbulanceAgent, HospitalAgent, DoctorAgent
from src.models import Location
from src.utils import setup_logging, print_header, console


def parse_args():
    parser = argparse.ArgumentParser(
        description="Golden Hour Response - Multi-Agent Emergency Coordination"
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # Run simulation
    sim_parser = subparsers.add_parser("simulate", help="Run emergency simulation")
    sim_parser.add_argument("--scenario", choices=["cardiac", "trauma", "multi"],
                           default="cardiac", help="Simulation scenario")
    
    # Run dashboard
    dash_parser = subparsers.add_parser("dashboard", help="Run web dashboard")
    dash_parser.add_argument("--port", type=int, default=8000, help="Dashboard port")
    
    # Run agent
    agent_parser = subparsers.add_parser("agent", help="Run individual agent")
    agent_parser.add_argument("--type", choices=["dispatch", "ambulance", "hospital", "doctor"],
                             required=True, help="Agent type")
    agent_parser.add_argument("--id", required=True, help="Agent ID")
    agent_parser.add_argument("--name", help="Agent name")
    
    # Demo mode
    demo_parser = subparsers.add_parser("demo", help="Run full demo with all agents")
    
    return parser.parse_args()


async def run_simulation(scenario: str):
    """Run a simulation scenario."""
    if scenario == "cardiac":
        from simulations.scenario_cardiac import run_cardiac_simulation
        await run_cardiac_simulation()
    else:
        console.print(f"[yellow]Scenario '{scenario}' not yet implemented[/yellow]")


def run_dashboard(port: int):
    """Run the web dashboard."""
    from dashboard.app import run_dashboard as start_dashboard
    console.print(f"[cyan]Starting dashboard on http://localhost:{port}[/cyan]")
    start_dashboard(port=port)


async def run_agent(agent_type: str, agent_id: str, name: str = None):
    """Run a single agent."""
    load_dotenv()
    setup_logging()
    
    if agent_type == "dispatch":
        agent = DispatchAgent(agent_id)
    elif agent_type == "ambulance":
        agent = AmbulanceAgent(
            agent_id, name or f"Ambulance {agent_id}",
            Location(latitude=19.0760, longitude=72.8777)
        )
    elif agent_type == "hospital":
        agent = HospitalAgent(
            agent_id, name or f"Hospital {agent_id}",
            Location(latitude=19.0509, longitude=72.8294)
        )
    elif agent_type == "doctor":
        agent = DoctorAgent(agent_id, name or "Doctor", "general")
    else:
        console.print(f"[red]Unknown agent type: {agent_type}[/red]")
        return
    
    print_header(f"Starting {agent.name}")
    
    success = await agent.start()
    if success:
        console.print(f"[green]Agent {agent_id} is running. Press Ctrl+C to stop.[/green]")
        try:
            while True:
                await asyncio.sleep(1)
        except KeyboardInterrupt:
            await agent.stop()
    else:
        console.print(f"[red]Failed to start agent {agent_id}[/red]")


async def run_demo():
    """Run full demo with all agents."""
    load_dotenv()
    setup_logging()
    print_header("🚨 GOLDEN HOUR RESPONSE - Full Demo")
    
    # Import and run simulation
    from simulations.scenario_cardiac import run_cardiac_simulation
    await run_cardiac_simulation()


def main():
    args = parse_args()
    
    if not args.command:
        # Default to demo
        args.command = "demo"
    
    if args.command == "simulate":
        asyncio.run(run_simulation(args.scenario))
    elif args.command == "dashboard":
        run_dashboard(args.port)
    elif args.command == "agent":
        asyncio.run(run_agent(args.type, args.id, getattr(args, 'name', None)))
    elif args.command == "demo":
        asyncio.run(run_demo())
    else:
        console.print("[yellow]Use --help for usage information[/yellow]")


if __name__ == "__main__":
    main()
