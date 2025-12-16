"""
Golden Hour Response - Real-Time Dashboard
FastAPI web dashboard with WebSocket for live updates.
"""

import asyncio
import json
from datetime import datetime
from typing import Dict, List, Set
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

# Dashboard state (in production, use Redis or similar)
dashboard_state = {
    "emergencies": {},
    "ambulances": {},
    "hospitals": {},
    "doctors": {},
    "events": []
}

# WebSocket connections
active_connections: Set[WebSocket] = set()

app = FastAPI(title="Golden Hour Response Dashboard")


class DashboardUpdate(BaseModel):
    type: str
    data: dict
    timestamp: str = None


async def broadcast(update: dict):
    """Broadcast update to all connected clients."""
    update["timestamp"] = datetime.now().isoformat()
    message = json.dumps(update)
    disconnected = set()
    for conn in active_connections:
        try:
            await conn.send_text(message)
        except:
            disconnected.add(conn)
    active_connections.difference_update(disconnected)


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time updates."""
    await websocket.accept()
    active_connections.add(websocket)
    
    # Send current state
    await websocket.send_text(json.dumps({
        "type": "initial_state",
        "data": dashboard_state,
        "timestamp": datetime.now().isoformat()
    }))
    
    try:
        while True:
            data = await websocket.receive_text()
            # Handle client messages if needed
            pass
    except WebSocketDisconnect:
        active_connections.discard(websocket)


@app.post("/api/emergency")
async def create_emergency(emergency: dict):
    """Receive emergency update from dispatch agent."""
    emergency_id = emergency.get("id")
    dashboard_state["emergencies"][emergency_id] = emergency
    dashboard_state["events"].append({
        "type": "emergency_created",
        "emergency_id": emergency_id,
        "timestamp": datetime.now().isoformat()
    })
    await broadcast({"type": "emergency", "data": emergency})
    return {"status": "ok"}


@app.post("/api/ambulance")
async def update_ambulance(ambulance: dict):
    """Receive ambulance update."""
    amb_id = ambulance.get("id")
    dashboard_state["ambulances"][amb_id] = ambulance
    await broadcast({"type": "ambulance", "data": ambulance})
    return {"status": "ok"}


@app.post("/api/hospital")
async def update_hospital(hospital: dict):
    """Receive hospital update."""
    hosp_id = hospital.get("id")
    dashboard_state["hospitals"][hosp_id] = hospital
    await broadcast({"type": "hospital", "data": hospital})
    return {"status": "ok"}


@app.post("/api/event")
async def add_event(event: dict):
    """Add timeline event."""
    event["timestamp"] = datetime.now().isoformat()
    dashboard_state["events"].append(event)
    # Keep only last 100 events
    dashboard_state["events"] = dashboard_state["events"][-100:]
    await broadcast({"type": "event", "data": event})
    return {"status": "ok"}


@app.get("/api/state")
async def get_state():
    """Get current dashboard state."""
    return dashboard_state


@app.get("/", response_class=HTMLResponse)
async def get_dashboard():
    """Serve dashboard HTML."""
    return DASHBOARD_HTML


# Dashboard HTML template
DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Golden Hour Response - Live Dashboard</title>
    <style>
        :root {
            --bg-primary: #0a0a0f;
            --bg-secondary: #12121a;
            --bg-card: #1a1a24;
            --text-primary: #ffffff;
            --text-secondary: #a0a0b0;
            --accent-red: #ef4444;
            --accent-green: #22c55e;
            --accent-yellow: #eab308;
            --accent-blue: #3b82f6;
            --accent-cyan: #06b6d4;
            --border: #2a2a3a;
        }
        
        * { margin: 0; padding: 0; box-sizing: border-box; }
        
        body {
            font-family: 'Inter', -apple-system, sans-serif;
            background: var(--bg-primary);
            color: var(--text-primary);
            min-height: 100vh;
        }
        
        .header {
            background: linear-gradient(135deg, var(--accent-red) 0%, #dc2626 100%);
            padding: 1.5rem 2rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        
        .header h1 {
            font-size: 1.5rem;
            font-weight: 700;
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }
        
        .status-badge {
            background: rgba(255,255,255,0.2);
            padding: 0.25rem 0.75rem;
            border-radius: 999px;
            font-size: 0.875rem;
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }
        
        .status-dot {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: var(--accent-green);
            animation: pulse 2s infinite;
        }
        
        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
        }
        
        .container {
            display: grid;
            grid-template-columns: 1fr 1fr 350px;
            gap: 1.5rem;
            padding: 1.5rem;
            max-width: 1800px;
            margin: 0 auto;
        }
        
        .card {
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 12px;
            overflow: hidden;
        }
        
        .card-header {
            background: var(--bg-secondary);
            padding: 1rem;
            border-bottom: 1px solid var(--border);
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        
        .card-header h2 {
            font-size: 1rem;
            font-weight: 600;
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }
        
        .card-body {
            padding: 1rem;
        }
        
        .emergency-list {
            display: flex;
            flex-direction: column;
            gap: 1rem;
        }
        
        .emergency-item {
            background: var(--bg-secondary);
            border-radius: 8px;
            padding: 1rem;
            border-left: 4px solid var(--accent-red);
        }
        
        .emergency-item.critical {
            border-left-color: var(--accent-red);
            animation: critical-pulse 1s infinite;
        }
        
        @keyframes critical-pulse {
            0%, 100% { background: var(--bg-secondary); }
            50% { background: rgba(239, 68, 68, 0.1); }
        }
        
        .emergency-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 0.5rem;
        }
        
        .emergency-type {
            font-weight: 600;
            text-transform: uppercase;
            font-size: 0.875rem;
        }
        
        .golden-hour {
            font-family: monospace;
            font-size: 1.25rem;
            font-weight: 700;
            padding: 0.25rem 0.5rem;
            border-radius: 4px;
            background: var(--accent-red);
        }
        
        .golden-hour.safe { background: var(--accent-green); }
        .golden-hour.warning { background: var(--accent-yellow); color: #000; }
        
        .ambulance-grid, .hospital-grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
            gap: 0.75rem;
        }
        
        .resource-card {
            background: var(--bg-secondary);
            border-radius: 8px;
            padding: 0.75rem;
            text-align: center;
        }
        
        .resource-icon { font-size: 1.5rem; margin-bottom: 0.25rem; }
        .resource-name { font-weight: 600; font-size: 0.875rem; }
        .resource-status { font-size: 0.75rem; color: var(--text-secondary); }
        .resource-status.available { color: var(--accent-green); }
        .resource-status.busy { color: var(--accent-yellow); }
        
        .timeline {
            max-height: 500px;
            overflow-y: auto;
        }
        
        .event {
            padding: 0.75rem;
            border-left: 2px solid var(--border);
            margin-left: 0.5rem;
            position: relative;
        }
        
        .event::before {
            content: '';
            position: absolute;
            left: -5px;
            top: 1rem;
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: var(--accent-blue);
        }
        
        .event.critical::before { background: var(--accent-red); }
        .event.success::before { background: var(--accent-green); }
        
        .event-time {
            font-size: 0.75rem;
            color: var(--text-secondary);
            margin-bottom: 0.25rem;
        }
        
        .event-message { font-size: 0.875rem; }
        
        .map-placeholder {
            background: var(--bg-secondary);
            height: 300px;
            display: flex;
            align-items: center;
            justify-content: center;
            color: var(--text-secondary);
            border-radius: 8px;
        }
        
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 1rem;
            margin-bottom: 1.5rem;
        }
        
        .stat-card {
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 8px;
            padding: 1rem;
            text-align: center;
        }
        
        .stat-value {
            font-size: 2rem;
            font-weight: 700;
            color: var(--accent-cyan);
        }
        
        .stat-label {
            font-size: 0.75rem;
            color: var(--text-secondary);
            text-transform: uppercase;
        }
        
        .empty-state {
            text-align: center;
            padding: 2rem;
            color: var(--text-secondary);
        }
    </style>
</head>
<body>
    <header class="header">
        <h1>🚨 Golden Hour Response</h1>
        <div class="status-badge">
            <span class="status-dot" id="connection-dot"></span>
            <span id="connection-status">Connecting...</span>
        </div>
    </header>
    
    <div class="stats-grid" style="padding: 1.5rem 1.5rem 0;">
        <div class="stat-card">
            <div class="stat-value" id="stat-emergencies">0</div>
            <div class="stat-label">Active Emergencies</div>
        </div>
        <div class="stat-card">
            <div class="stat-value" id="stat-ambulances">0</div>
            <div class="stat-label">Ambulances</div>
        </div>
        <div class="stat-card">
            <div class="stat-value" id="stat-hospitals">0</div>
            <div class="stat-label">Hospitals</div>
        </div>
        <div class="stat-card">
            <div class="stat-value" id="stat-success">100%</div>
            <div class="stat-label">Golden Hour Rate</div>
        </div>
    </div>
    
    <div class="container">
        <div class="card">
            <div class="card-header">
                <h2>🚨 Active Emergencies</h2>
                <span id="emergency-count">0</span>
            </div>
            <div class="card-body">
                <div class="emergency-list" id="emergency-list">
                    <div class="empty-state">No active emergencies</div>
                </div>
            </div>
        </div>
        
        <div>
            <div class="card" style="margin-bottom: 1.5rem;">
                <div class="card-header">
                    <h2>🚑 Ambulances</h2>
                </div>
                <div class="card-body">
                    <div class="ambulance-grid" id="ambulance-grid">
                        <div class="empty-state">No ambulances registered</div>
                    </div>
                </div>
            </div>
            
            <div class="card">
                <div class="card-header">
                    <h2>🏥 Hospitals</h2>
                </div>
                <div class="card-body">
                    <div class="hospital-grid" id="hospital-grid">
                        <div class="empty-state">No hospitals registered</div>
                    </div>
                </div>
            </div>
        </div>
        
        <div class="card">
            <div class="card-header">
                <h2>📋 Event Timeline</h2>
            </div>
            <div class="card-body timeline" id="timeline">
                <div class="empty-state">Waiting for events...</div>
            </div>
        </div>
    </div>
    
    <script>
        let ws;
        let state = { emergencies: {}, ambulances: {}, hospitals: {}, events: [] };
        
        function connect() {
            ws = new WebSocket(`ws://${window.location.host}/ws`);
            
            ws.onopen = () => {
                document.getElementById('connection-status').textContent = 'Connected';
                document.getElementById('connection-dot').style.background = '#22c55e';
            };
            
            ws.onclose = () => {
                document.getElementById('connection-status').textContent = 'Disconnected';
                document.getElementById('connection-dot').style.background = '#ef4444';
                setTimeout(connect, 3000);
            };
            
            ws.onmessage = (event) => {
                const update = JSON.parse(event.data);
                handleUpdate(update);
            };
        }
        
        function handleUpdate(update) {
            if (update.type === 'initial_state') {
                state = update.data;
            } else if (update.type === 'emergency') {
                state.emergencies[update.data.id] = update.data;
            } else if (update.type === 'ambulance') {
                state.ambulances[update.data.id] = update.data;
            } else if (update.type === 'hospital') {
                state.hospitals[update.data.id] = update.data;
            } else if (update.type === 'event') {
                state.events.push(update.data);
            }
            render();
        }
        
        function render() {
            // Stats
            document.getElementById('stat-emergencies').textContent = Object.keys(state.emergencies).length;
            document.getElementById('stat-ambulances').textContent = Object.keys(state.ambulances).length;
            document.getElementById('stat-hospitals').textContent = Object.keys(state.hospitals).length;
            
            // Emergencies
            const emergencyList = document.getElementById('emergency-list');
            const emergencies = Object.values(state.emergencies);
            if (emergencies.length === 0) {
                emergencyList.innerHTML = '<div class="empty-state">No active emergencies</div>';
            } else {
                emergencyList.innerHTML = emergencies.map(e => `
                    <div class="emergency-item ${e.severity}">
                        <div class="emergency-header">
                            <span class="emergency-type">${e.type} - ${e.severity}</span>
                            <span class="golden-hour ${getTimeClass(e.timer?.remaining_minutes || 60)}">
                                ${formatTime(e.timer?.remaining_minutes || 60)}
                            </span>
                        </div>
                        <div style="color: var(--text-secondary); font-size: 0.875rem;">
                            ${e.id} | ${e.status || 'processing'}
                        </div>
                    </div>
                `).join('');
            }
            document.getElementById('emergency-count').textContent = emergencies.length;
            
            // Ambulances
            const ambulanceGrid = document.getElementById('ambulance-grid');
            const ambulances = Object.values(state.ambulances);
            if (ambulances.length === 0) {
                ambulanceGrid.innerHTML = '<div class="empty-state">No ambulances</div>';
            } else {
                ambulanceGrid.innerHTML = ambulances.map(a => `
                    <div class="resource-card">
                        <div class="resource-icon">🚑</div>
                        <div class="resource-name">${a.name || a.id}</div>
                        <div class="resource-status ${a.status}">${a.status}</div>
                    </div>
                `).join('');
            }
            
            // Hospitals
            const hospitalGrid = document.getElementById('hospital-grid');
            const hospitals = Object.values(state.hospitals);
            if (hospitals.length === 0) {
                hospitalGrid.innerHTML = '<div class="empty-state">No hospitals</div>';
            } else {
                hospitalGrid.innerHTML = hospitals.map(h => `
                    <div class="resource-card">
                        <div class="resource-icon">🏥</div>
                        <div class="resource-name">${h.name || h.id}</div>
                        <div class="resource-status">ER: ${h.er_beds_available || 0}</div>
                    </div>
                `).join('');
            }
            
            // Timeline
            const timeline = document.getElementById('timeline');
            if (state.events.length === 0) {
                timeline.innerHTML = '<div class="empty-state">Waiting for events...</div>';
            } else {
                timeline.innerHTML = state.events.slice(-20).reverse().map(e => `
                    <div class="event ${e.type === 'critical' ? 'critical' : ''}">
                        <div class="event-time">${formatEventTime(e.timestamp)}</div>
                        <div class="event-message">${e.message || e.type}</div>
                    </div>
                `).join('');
            }
        }
        
        function getTimeClass(minutes) {
            if (minutes <= 10) return 'critical';
            if (minutes <= 30) return 'warning';
            return 'safe';
        }
        
        function formatTime(minutes) {
            const m = Math.floor(minutes);
            const s = Math.floor((minutes - m) * 60);
            return `${m}:${s.toString().padStart(2, '0')}`;
        }
        
        function formatEventTime(timestamp) {
            if (!timestamp) return '';
            const date = new Date(timestamp);
            return date.toLocaleTimeString();
        }
        
        connect();
    </script>
</body>
</html>
"""


def run_dashboard(host: str = "0.0.0.0", port: int = 8000):
    """Run the dashboard server."""
    import uvicorn
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    run_dashboard()
