# 🚨 Golden Hour Response

> **Multi-Agent Emergency Healthcare Coordination using Zynd Protocol**

A decentralized AI agent network that coordinates ambulances, hospitals, and specialists to save lives during the critical 60-minute "Golden Hour" after trauma.

![Python](https://img.shields.io/badge/Python-3.12+-blue)
![ZyndAI](https://img.shields.io/badge/ZyndAI-0.1.5-green)
![LangChain](https://img.shields.io/badge/LangChain-0.3-orange)

---

## 🎯 Problem Statement

**The Crisis**: After a serious accident, disconnected emergency responders, hospitals, and specialists fail to coordinate—wasting precious minutes when every second counts.

**Our Solution**: A network of AI agents that:
- 🚨 **Dispatch** - Central coordinator that receives emergencies and assigns resources
- 🚑 **Ambulance** - Mobile units with real-time location and vitals reporting
- 🏥 **Hospital** - Facilities with capacity tracking and team activation
- 👨‍⚕️ **Doctor** - Specialists providing remote guidance

All agents communicate securely via the **Zynd Protocol** with:
- ✅ Decentralized Identity (DID) authentication
- ✅ End-to-end encrypted MQTT messaging
- ✅ ML-powered agent discovery

---

## 📦 Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/zynd-ai-agent.git
cd zynd-ai-agent

# Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt
```

---

## ⚙️ Configuration

### 1. Get Zynd Credentials

1. Go to [dashboard.zynd.ai](https://dashboard.zynd.ai)
2. Connect your MetaMask wallet
3. Create **4 agents** (Dispatch, Ambulance, Hospital, Doctor)
4. Download each agent's `identity_credential.json`
5. Copy each agent's **Agent Seed**

### 2. Set Up Environment

```bash
# Copy environment template
copy .env.example .env

# Edit .env with your credentials
notepad .env
```

Required variables:
```env
OPENROUTER_API_KEY=your_openrouter_key
DISPATCH_AGENT_SEED=your_dispatch_seed
AMBULANCE_AGENT_SEED=your_ambulance_seed
HOSPITAL_AGENT_SEED=your_hospital_seed
DOCTOR_AGENT_SEED=your_doctor_seed
```

### 3. Add Credential Files

Place credential files in `credentials/` folder:
```
credentials/
├── dispatch_credential.json
├── ambulance_credential.json
├── hospital_credential.json
└── doctor_credential.json
```

---

## 🚀 Quick Start

### Run Demo Simulation

```bash
python main.py demo
```

This runs a cardiac emergency simulation showing full multi-agent coordination.

### Run Web Dashboard

```bash
python main.py dashboard --port 8000
```

Open [http://localhost:8000](http://localhost:8000) for real-time monitoring.

### Run Specific Simulation

```bash
python main.py simulate --scenario cardiac
```

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    ZyndAI Network                           │
│  ┌─────────────────┐   ┌─────────────────┐                 │
│  │  MQTT Broker    │   │  Agent Registry │                 │
│  │  (Encrypted)    │   │  (Discovery)    │                 │
│  └────────┬────────┘   └────────┬────────┘                 │
└───────────┼─────────────────────┼───────────────────────────┘
            │                     │
     ┌──────┴──────┬──────────────┼────────────┐
     ▼             ▼              ▼            ▼
┌─────────┐  ┌─────────┐  ┌─────────────┐  ┌─────────┐
│ 🚨      │  │ 🚑      │  │ 🏥          │  │ 👨‍⚕️      │
│ Dispatch│←→│Ambulance│←→│  Hospital   │←→│ Doctor  │
│  Agent  │  │  Agent  │  │   Agent     │  │  Agent  │
└─────────┘  └─────────┘  └─────────────┘  └─────────┘
     │             │              │            │
     └─────────────┴──────────────┴────────────┘
                    LangChain + OpenRouter LLM
```

---

## 📁 Project Structure

```
zynd-ai-agent/
├── src/
│   ├── agents/           # Agent implementations
│   │   ├── base_agent.py     # Base class with ZyndAI
│   │   ├── dispatch_agent.py # Central coordinator
│   │   ├── ambulance_agent.py
│   │   ├── hospital_agent.py
│   │   └── doctor_agent.py
│   ├── models/           # Pydantic data models
│   ├── utils/            # Geo, timing, logging
│   └── config.py         # Configuration
├── simulations/          # Demo scenarios
├── dashboard/            # Web UI
├── credentials/          # Your ZyndAI credentials
├── main.py              # CLI entry point
└── requirements.txt
```

---

## 🔧 Agent Capabilities

| Agent | Capabilities | LangChain Tools |
|-------|-------------|-----------------|
| **Dispatch** | emergency_dispatch, agent_coordination, timeline_monitoring | create_emergency, find_ambulances, dispatch_ambulance, find_hospitals |
| **Ambulance** | patient_transport, vital_monitoring, gps_tracking | accept_dispatch, report_location, report_vitals, notify_arrived |
| **Hospital** | trauma_care, cardiac_care, bed_management | report_capacity, prepare_for_patient, confirm_arrival |
| **Doctor** | remote_consultation, treatment_planning | provide_guidance, confirm_availability |

---

## 🔐 Security Features

- **DID Authentication**: Each agent has a unique Decentralized Identifier
- **ECIES Encryption**: All messages encrypted end-to-end
- **Credential Verification**: Agents verify each other before trust
- **No Plaintext Data**: Patient info never transmitted in the clear

---

## 📊 Golden Hour Timer

The system tracks the critical 60-minute window:

| Time Remaining | Status | Action |
|----------------|--------|--------|
| 31-60 min | ✅ SAFE | Normal operations |
| 21-30 min | ⏰ CAUTION | Monitor closely |
| 11-20 min | ⚠️ WARNING | Expedite all processes |
| 0-10 min | 🚨 CRITICAL | Emergency escalation |
| Expired | 💀 FAILED | Case flagged |

---

## 🤝 Contributing

This project was created for the **ZYND AICKATHON** hackathon.

---

## 📄 License

MIT License - See [LICENSE](LICENSE) for details.

---

## 🙏 Acknowledgments

- [Zynd Protocol](https://zynd.ai) - Decentralized AI agent communication
- [LangChain](https://langchain.com) - AI agent framework
- [OpenRouter](https://openrouter.ai) - LLM API gateway

---

**Built with ❤️ for saving lives**
