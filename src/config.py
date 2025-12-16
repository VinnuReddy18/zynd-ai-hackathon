"""
Golden Hour Response - Configuration
Centralized configuration management using pydantic-settings.
"""

from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Optional
from functools import lru_cache
import os


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # OpenRouter / LLM Configuration
    openrouter_api_key: str = Field(
        default="", 
        alias="OPENROUTER_API_KEY",
        description="OpenRouter API key for LLM access"
    )
    llm_model: str = Field(
        default="anthropic/claude-3-haiku",
        alias="LLM_MODEL",
        description="OpenRouter model identifier"
    )
    
    # Optional OpenAI direct access
    openai_api_key: Optional[str] = Field(
        default=None,
        alias="OPENAI_API_KEY"
    )
    
    # Agent Seeds (from ZyndAI Dashboard)
    dispatch_agent_seed: str = Field(default="", alias="DISPATCH_AGENT_SEED")
    ambulance_agent_seed: str = Field(default="", alias="AMBULANCE_AGENT_SEED")
    hospital_agent_seed: str = Field(default="", alias="HOSPITAL_AGENT_SEED")
    doctor_agent_seed: str = Field(default="", alias="DOCTOR_AGENT_SEED")
    
    # ZyndAI Network
    zynd_registry_url: str = Field(
        default="https://registry.zynd.ai",
        alias="ZYND_REGISTRY_URL"
    )
    zynd_mqtt_broker: str = Field(
        default="mqtt://registry.zynd.ai:1883",
        alias="ZYND_MQTT_BROKER"
    )
    
    # Dashboard
    dashboard_host: str = Field(default="0.0.0.0", alias="DASHBOARD_HOST")
    dashboard_port: int = Field(default=8000, alias="DASHBOARD_PORT")
    
    # Paths
    credentials_dir: str = Field(
        default="./credentials",
        description="Directory containing agent credential files"
    )
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"
    
    def get_credential_path(self, agent_type: str) -> str:
        """Get the credential file path for a specific agent type."""
        return os.path.join(self.credentials_dir, f"{agent_type}_credential.json")
    
    def get_agent_seed(self, agent_type: str) -> str:
        """Get the agent seed for a specific agent type."""
        seed_map = {
            "dispatch": self.dispatch_agent_seed,
            "ambulance": self.ambulance_agent_seed,
            "hospital": self.hospital_agent_seed,
            "doctor": self.doctor_agent_seed,
        }
        return seed_map.get(agent_type, "")


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


# Agent type constants
class AgentType:
    DISPATCH = "dispatch"
    AMBULANCE = "ambulance"
    HOSPITAL = "hospital"
    DOCTOR = "doctor"


# Message type constants (for ZyndAI communication)
class MessageType:
    EMERGENCY_ALERT = "emergency_alert"
    DISPATCH_REQUEST = "dispatch_request"
    DISPATCH_ACCEPT = "dispatch_accept"
    LOCATION_UPDATE = "location_update"
    VITALS_UPDATE = "vitals_update"
    HOSPITAL_QUERY = "hospital_query"
    HOSPITAL_RESPONSE = "hospital_response"
    SPECIALIST_PAGE = "specialist_page"
    SPECIALIST_CONFIRM = "specialist_confirm"
    GUIDANCE = "guidance"
    PATIENT_ARRIVED = "patient_arrived"
    STATUS_UPDATE = "status_update"


# Emergency topics for MQTT
class Topics:
    EMERGENCIES = "golden-hour/emergencies"
    DISPATCH = "golden-hour/dispatch"
    AMBULANCES = "golden-hour/ambulances"
    HOSPITALS = "golden-hour/hospitals"
    DOCTORS = "golden-hour/doctors"
    BROADCASTS = "golden-hour/broadcasts"
