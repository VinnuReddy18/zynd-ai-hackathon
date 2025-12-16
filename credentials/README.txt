# =============================================================================
# CREDENTIAL SETUP INSTRUCTIONS
# =============================================================================
# 
# You need BOTH the identity_credential.json AND the agent seed for each agent!
# They are cryptographically linked and BOTH are required.
#
# STEPS:
# 1. Go to https://dashboard.zynd.ai
# 2. Connect your MetaMask wallet
# 3. Create 4 agents with these suggested capabilities:
#
#    DISPATCH AGENT:
#    - Name: "Golden Hour Dispatch"
#    - Capabilities: emergency_dispatch, agent_coordination, timeline_monitoring
#
#    AMBULANCE AGENT:
#    - Name: "Ambulance Unit"  
#    - Capabilities: patient_transport, vital_monitoring, gps_tracking, emergency_care
#
#    HOSPITAL AGENT:
#    - Name: "Hospital Coordinator"
#    - Capabilities: trauma_care, cardiac_care, bed_management, emergency_room
#
#    DOCTOR AGENT:
#    - Name: "Specialist"
#    - Capabilities: remote_consultation, treatment_planning, cardiology
#
# 4. For each agent you create:
#    a) Click on the agent to view details
#    b) Go to "Credentials" tab
#    c) Download the DID Document Credential JSON file
#    d) Rename and save it here as:
#       - dispatch_credential.json
#       - ambulance_credential.json
#       - hospital_credential.json
#       - doctor_credential.json
#    e) Copy the "Agent Seed" and add it to your .env file
#
# =============================================================================

# This folder should contain:
# - dispatch_credential.json
# - ambulance_credential.json
# - hospital_credential.json
# - doctor_credential.json
#
# These files are gitignored for security - never commit them!
