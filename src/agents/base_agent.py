"""
Golden Hour Response - Base Healthcare Agent
Base class for all healthcare agents in the Golden Hour network.
Provides ZyndAI integration, LangChain setup, and common functionality.
"""

import os
import json
import asyncio
from abc import ABC, abstractmethod
from typing import Optional, List, Dict, Any, Callable
from datetime import datetime

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_core.tools import BaseTool
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

# Try different import paths for LangChain agents (version compatibility)
# LangChain 1.x moved agents to langgraph or langchain-classic
AgentExecutor = None
create_tool_calling_agent = None

try:
    # Try langchain-classic first (has the old API)
    from langchain_classic.agents import AgentExecutor, create_tool_calling_agent
except ImportError:
    try:
        # Try langgraph prebuilt agents
        from langgraph.prebuilt import create_react_agent
        # We'll use create_react_agent instead
        create_tool_calling_agent = None
    except ImportError:
        pass

from ..config import get_settings, AgentType, MessageType, Topics
from ..models import GoldenHourMessage, Location, AgentStatus
from ..utils import (
    get_agent_logger,
    print_success,
    print_error,
    print_info,
    print_message_sent,
    print_message_received,
)

# Import ZyndAI SDK
try:
    from zyndai_agent.agent import AgentConfig, ZyndAIAgent
    ZYNDAI_AVAILABLE = True
except ImportError:
    ZYNDAI_AVAILABLE = False
    print_error("ZyndAI SDK not installed. Run: pip install zyndai-agent")


class HealthcareAgent(ABC):
    """
    Base class for all healthcare agents in the Golden Hour network.
    
    Provides:
    - ZyndAI network integration (discovery, communication)
    - LangChain agent setup with OpenRouter
    - Message handling and routing
    - Status management
    """
    
    def __init__(
        self,
        agent_type: str,
        agent_id: str,
        name: str,
        capabilities: List[str],
        location: Optional[Location] = None,
        system_prompt: Optional[str] = None,
    ):
        """
        Initialize healthcare agent.
        
        Args:
            agent_type: Type of agent (dispatch, ambulance, hospital, doctor)
            agent_id: Unique identifier for this agent instance
            name: Human-readable name
            capabilities: List of agent capabilities for discovery
            location: Current location (optional)
            system_prompt: Custom system prompt for LLM
        """
        self.agent_type = agent_type
        self.agent_id = agent_id
        self.name = name
        self.capabilities = capabilities
        self.location = location
        self.status = AgentStatus.OFFLINE
        
        self.settings = get_settings()
        self.logger = get_agent_logger(agent_type, agent_id)
        
        # ZyndAI agent (initialized on start)
        self.zynd_agent: Optional["ZyndAIAgent"] = None
        self.did_identifier: Optional[str] = None
        
        # LangChain components
        self.llm: Optional[ChatOpenAI] = None
        self.agent_executor: Optional[AgentExecutor] = None
        self.tools: List[BaseTool] = []
        self.system_prompt = system_prompt or self._get_default_system_prompt()
        
        # Message handling
        self.message_handlers: List[Callable] = []
        self.message_history: List[GoldenHourMessage] = []
        self.connected_agents: Dict[str, Dict] = {}
        
        # Callbacks
        self.on_message_received: Optional[Callable] = None
        self.on_status_change: Optional[Callable] = None
    
    def _get_default_system_prompt(self) -> str:
        """Get default system prompt for this agent type."""
        return f"""You are {self.name}, a {self.agent_type} agent in the Golden Hour emergency response network.

Your role is to help coordinate emergency medical responses within the critical 60-minute "Golden Hour" window.

Your capabilities: {', '.join(self.capabilities)}

IMPORTANT GUIDELINES:
- Prioritize patient safety above all else
- Communicate clearly and concisely
- Respond quickly - every second counts in emergencies
- Coordinate with other agents in the network
- Track time remaining in the golden hour

Respond in a professional, urgent but calm medical context."""
    
    async def start(self) -> bool:
        """
        Start the agent and connect to the ZyndAI network.
        
        Returns:
            True if successfully connected
        """
        self.logger.info("Starting agent", name=self.name)
        
        # Initialize LLM with OpenRouter
        if not self._setup_llm():
            return False
        
        # Initialize ZyndAI connection
        if ZYNDAI_AVAILABLE:
            if not await self._connect_to_zynd():
                self.logger.warning("Failed to connect to ZyndAI, running in offline mode")
        else:
            self.logger.warning("ZyndAI SDK not available, running in simulation mode")
        
        # Set up agent tools
        self._setup_tools()
        
        # Create LangChain agent executor
        self._create_agent_executor()
        
        self.status = AgentStatus.AVAILABLE
        self._notify_status_change()
        
        print_success(f"{self.name} [{self.agent_id}] started successfully")
        return True
    
    def _setup_llm(self) -> bool:
        """Set up LLM with OpenRouter."""
        try:
            api_key = self.settings.openrouter_api_key
            if not api_key:
                # Fall back to OpenAI key if available
                api_key = self.settings.openai_api_key
                if api_key:
                    self.llm = ChatOpenAI(
                        model="gpt-3.5-turbo",
                        temperature=0.3,
                        api_key=api_key
                    )
                else:
                    self.logger.error("No API key configured")
                    return False
            else:
                # Use OpenRouter
                self.llm = ChatOpenAI(
                    model=self.settings.llm_model,
                    temperature=0.3,
                    api_key=api_key,
                    base_url="https://openrouter.ai/api/v1",
                    default_headers={
                        "HTTP-Referer": "https://golden-hour-response.local",
                        "X-Title": "Golden Hour Response System"
                    }
                )
            
            self.logger.info("LLM configured", model=self.settings.llm_model)
            return True
            
        except Exception as e:
            self.logger.error("Failed to set up LLM", error=str(e))
            return False
    
    async def _connect_to_zynd(self) -> bool:
        """Connect to ZyndAI network."""
        try:
            credential_path = self.settings.get_credential_path(self.agent_type)
            agent_seed = self.settings.get_agent_seed(self.agent_type)
            
            if not os.path.exists(credential_path):
                self.logger.warning(
                    "Credential file not found",
                    path=credential_path
                )
                return False
            
            if not agent_seed:
                self.logger.warning("Agent seed not configured")
                return False
            
            agent_config = AgentConfig(
                auto_reconnect=True,
                message_history_limit=100,
                registry_url=self.settings.zynd_registry_url,
                mqtt_broker_url=self.settings.zynd_mqtt_broker,
                identity_credential_path=credential_path,
                secret_seed=agent_seed
            )
            
            self.zynd_agent = ZyndAIAgent(agent_config=agent_config)
            
            # Set up message handler
            self.zynd_agent.add_message_handler(self._handle_zynd_message)
            
            # Try to get our DID (may not be available immediately)
            try:
                identity = self.zynd_agent.get_identity_document()
                if identity:
                    self.did_identifier = identity.get("id")
                    self.logger.info("Connected to ZyndAI", did=self.did_identifier)
                else:
                    # Connection succeeded but identity not available yet
                    self.logger.info("Connected to ZyndAI network")
            except Exception:
                # Connection still works even without identity doc
                self.logger.info("Connected to ZyndAI network")
            
            return True
            
        except Exception as e:
            self.logger.error("ZyndAI connection failed", error=str(e))
            return False
    
    def _handle_zynd_message(self, message, topic: str):
        """Handle incoming ZyndAI message."""
        try:
            # Parse as GoldenHourMessage
            if hasattr(message, 'content'):
                content = message.content
            else:
                content = str(message)
            
            gh_message = GoldenHourMessage.from_json(content)
            
            self.logger.info(
                "Message received",
                from_agent=gh_message.sender_id,
                msg_type=gh_message.type
            )
            
            print_message_received(
                gh_message.sender_id,
                self.agent_id,
                gh_message.type
            )
            
            # Store in history
            self.message_history.append(gh_message)
            
            # Call registered handlers
            for handler in self.message_handlers:
                try:
                    handler(gh_message)
                except Exception as e:
                    self.logger.error("Handler error", error=str(e))
            
            # Call main callback
            if self.on_message_received:
                self.on_message_received(gh_message)
            
            # Process with agent-specific logic
            asyncio.create_task(self._process_message(gh_message))
            
        except Exception as e:
            self.logger.error("Message handling error", error=str(e))
    
    @abstractmethod
    async def _process_message(self, message: GoldenHourMessage):
        """
        Process an incoming message (agent-specific implementation).
        
        Args:
            message: The received message
        """
        pass
    
    @abstractmethod
    def _setup_tools(self):
        """Set up LangChain tools for this agent type."""
        pass
    
    def _create_agent_executor(self):
        """Create LangChain agent executor with tools."""
        if not self.llm:
            return
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", self.system_prompt),
            MessagesPlaceholder(variable_name="chat_history", optional=True),
            ("human", "{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad", optional=True),
        ])
        
        if self.tools and create_tool_calling_agent and AgentExecutor:
            # Use classic agent executor if available
            try:
                agent = create_tool_calling_agent(self.llm, self.tools, prompt)
                self.agent_executor = AgentExecutor(
                    agent=agent,
                    tools=self.tools,
                    verbose=False,
                    handle_parsing_errors=True
                )
                return
            except Exception as e:
                self.logger.warning(f"Failed to create tool calling agent: {e}")
        
        # Fallback: Simple chain without tools (works with any LangChain version)
        self.agent_executor = prompt | self.llm
    
    async def think(self, input_text: str, context: Optional[Dict] = None) -> str:
        """
        Use the LLM to think about a situation and generate a response.
        
        Args:
            input_text: The input/question to process
            context: Optional context dictionary
        
        Returns:
            The agent's response
        """
        if not self.agent_executor:
            return "Agent not initialized"
        
        try:
            if hasattr(self.agent_executor, 'invoke'):
                result = await asyncio.to_thread(
                    self.agent_executor.invoke,
                    {"input": input_text, "chat_history": []}
                )
                if isinstance(result, dict):
                    return result.get("output", str(result))
                return str(result)
            else:
                # Simple chain
                response = await asyncio.to_thread(
                    self.agent_executor.invoke,
                    {"input": input_text}
                )
                return response.content if hasattr(response, 'content') else str(response)
        except Exception as e:
            self.logger.error("Think error", error=str(e))
            return f"Error: {str(e)}"
    
    def discover_agents(
        self,
        capabilities: List[str],
        match_score_gte: float = 0.5,
        top_k: int = 10
    ) -> List[Dict]:
        """
        Discover other agents on the network by capability.
        
        Args:
            capabilities: Required capabilities
            match_score_gte: Minimum match score
            top_k: Maximum results
        
        Returns:
            List of matching agent info dicts
        """
        if not self.zynd_agent:
            self.logger.warning("Cannot discover agents - not connected to ZyndAI")
            return []
        
        try:
            agents = self.zynd_agent.search_agents_by_capabilities(
                capabilities=capabilities,
                match_score_gte=match_score_gte,
                top_k=top_k
            )
            
            self.logger.info(
                "Agent discovery complete",
                capabilities=capabilities,
                found=len(agents)
            )
            
            return agents
            
        except Exception as e:
            self.logger.error("Discovery error", error=str(e))
            return []
    
    def connect_to_agent(self, agent_info: Dict) -> bool:
        """
        Connect to another agent for direct communication.
        
        Args:
            agent_info: Agent information from discovery
        
        Returns:
            True if connected
        """
        if not self.zynd_agent:
            return False
        
        try:
            self.zynd_agent.connect_agent(agent_info)
            agent_id = agent_info.get('id') or agent_info.get('didIdentifier')
            self.connected_agents[agent_id] = agent_info
            
            self.logger.info(
                "Connected to agent",
                target_name=agent_info.get('name'),
                target_did=agent_info.get('didIdentifier')
            )
            
            return True
            
        except Exception as e:
            self.logger.error("Connection error", error=str(e))
            return False
    
    def send_message(
        self,
        message_type: str,
        payload: Dict[str, Any],
        emergency_id: Optional[str] = None,
        priority: int = 5,
        requires_response: bool = False
    ) -> bool:
        """
        Send a message to the currently connected agent.
        
        Args:
            message_type: Type of message (from MessageType)
            payload: Message payload
            emergency_id: Related emergency ID
            priority: Priority 1-10 (1=highest)
            requires_response: Whether response is expected
        
        Returns:
            True if sent successfully
        """
        if not self.zynd_agent:
            self.logger.warning("Cannot send - not connected")
            return False
        
        try:
            message = GoldenHourMessage(
                type=message_type,
                sender_id=self.agent_id,
                sender_type=self.agent_type,
                emergency_id=emergency_id,
                payload=payload,
                priority=priority,
                requires_response=requires_response
            )
            
            self.zynd_agent.send_message(
                message.to_json(),
                message_type=message_type
            )
            
            print_message_sent(
                self.agent_id,
                "connected_agent",
                message_type
            )
            
            return True
            
        except Exception as e:
            self.logger.error("Send error", error=str(e))
            return False
    
    def broadcast(
        self,
        message_type: str,
        payload: Dict[str, Any],
        topic: str,
        emergency_id: Optional[str] = None
    ) -> bool:
        """
        Broadcast a message to a topic.
        
        Args:
            message_type: Type of message
            payload: Message payload
            topic: MQTT topic
            emergency_id: Related emergency ID
        
        Returns:
            True if sent successfully
        """
        if not self.zynd_agent:
            self.logger.warning("Cannot broadcast - not connected")
            return False
        
        try:
            message = GoldenHourMessage(
                type=message_type,
                sender_id=self.agent_id,
                sender_type=self.agent_type,
                emergency_id=emergency_id,
                payload=payload,
                priority=5
            )
            
            # Change topic and send
            self.zynd_agent.change_outbox_topic(topic)
            self.zynd_agent.send_message(
                message.to_json(),
                message_type="broadcast"
            )
            
            self.logger.info("Broadcast sent", topic=topic, msg_type=message_type)
            
            return True
            
        except Exception as e:
            self.logger.error("Broadcast error", error=str(e))
            return False
    
    def add_message_handler(self, handler: Callable[[GoldenHourMessage], None]):
        """Add a message handler callback."""
        self.message_handlers.append(handler)
    
    def set_status(self, status: AgentStatus):
        """Update agent status."""
        old_status = self.status
        self.status = status
        
        if old_status != status:
            self.logger.info("Status changed", old=old_status, new=status)
            self._notify_status_change()
    
    def _notify_status_change(self):
        """Notify callback of status change."""
        if self.on_status_change:
            self.on_status_change(self.status)
    
    def get_status_dict(self) -> Dict:
        """Get agent status as dictionary."""
        return {
            "agent_id": self.agent_id,
            "agent_type": self.agent_type,
            "name": self.name,
            "status": self.status.value,
            "capabilities": self.capabilities,
            "location": self.location.model_dump() if self.location else None,
            "did_identifier": self.did_identifier,
            "connected": self.zynd_agent is not None,
            "connected_agents": list(self.connected_agents.keys())
        }
    
    async def stop(self):
        """Gracefully stop the agent."""
        self.status = AgentStatus.OFFLINE
        self._notify_status_change()
        
        # Clean up ZyndAI connection if needed
        if self.zynd_agent:
            try:
                # SDK cleanup if available
                pass
            except:
                pass
        
        self.logger.info("Agent stopped")
        print_info(f"{self.name} [{self.agent_id}] stopped")
