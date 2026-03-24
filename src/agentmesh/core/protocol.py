"""AgentMesh Protocol (AMP) implementation."""

from dataclasses import dataclass, field
from typing import Any, Optional, List, Dict
from enum import Enum
import uuid
from datetime import datetime


class MessageType(Enum):
    """Message types in the AgentMesh protocol."""
    EVENT = "event"
    COMMAND = "command"
    QUERY = "query"
    RESPONSE = "response"
    BROADCAST = "broadcast"


class Priority(Enum):
    """Message priority levels."""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class Capability:
    """An agent capability."""
    name: str
    description: str = ""
    version: str = "1.0"
    parameters: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "version": self.version,
            "parameters": self.parameters,
        }


@dataclass
class AgentIdentity:
    """Identity of an agent in the mesh."""
    agent_id: str
    name: str
    capabilities: List[Capability] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "name": self.name,
            "capabilities": [c.to_dict() for c in self.capabilities],
            "metadata": self.metadata,
        }


@dataclass
class Event:
    """An event in the AgentMesh protocol."""
    name: str
    data: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "data": self.data,
            "timestamp": self.timestamp.isoformat(),
        }


@dataclass
class Message:
    """A message in the AgentMesh protocol."""
    version: str = "1.0"
    message_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = field(default_factory=datetime.utcnow)
    message_type: MessageType = MessageType.EVENT
    source: Optional[AgentIdentity] = None
    target_type: str = "broadcast"  # broadcast, direct, semantic
    target_capabilities: List[str] = field(default_factory=list)
    target_agent_id: Optional[str] = None
    event: Optional[Event] = None
    data: Dict[str, Any] = field(default_factory=dict)
    conversation_id: Optional[str] = None
    reply_to: Optional[str] = None
    priority: Priority = Priority.NORMAL
    ttl: int = 300  # Time to live in seconds
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "version": self.version,
            "message_id": self.message_id,
            "timestamp": self.timestamp.isoformat(),
            "message_type": self.message_type.value,
            "source": self.source.to_dict() if self.source else None,
            "target": {
                "type": self.target_type,
                "capabilities": self.target_capabilities,
                "agent_id": self.target_agent_id,
            },
            "event": self.event.to_dict() if self.event else None,
            "data": self.data,
            "context": {
                "conversation_id": self.conversation_id,
                "reply_to": self.reply_to,
                "priority": self.priority.value,
            },
            "ttl": self.ttl,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Message":
        """Create a Message from a dictionary."""
        source_data = data.get("source")
        source = None
        if source_data:
            caps = [Capability(**c) for c in source_data.get("capabilities", [])]
            source = AgentIdentity(
                agent_id=source_data["agent_id"],
                name=source_data["name"],
                capabilities=caps,
                metadata=source_data.get("metadata", {}),
            )
        
        event_data = data.get("event")
        event = None
        if event_data:
            event = Event(
                name=event_data["name"],
                data=event_data.get("data", {}),
            )
        
        target = data.get("target", {})
        context = data.get("context", {})
        
        return cls(
            version=data.get("version", "1.0"),
            message_id=data.get("message_id", str(uuid.uuid4())),
            message_type=MessageType(data.get("message_type", "event")),
            source=source,
            target_type=target.get("type", "broadcast"),
            target_capabilities=target.get("capabilities", []),
            target_agent_id=target.get("agent_id"),
            event=event,
            data=data.get("data", {}),
            conversation_id=context.get("conversation_id"),
            reply_to=context.get("reply_to"),
            priority=Priority(context.get("priority", "normal")),
            ttl=data.get("ttl", 300),
        )
