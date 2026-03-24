"""AgentMesh message broker."""

import asyncio
import json
from typing import Dict, List, Optional, Set
from dataclasses import dataclass, field
import websockets
from websockets.server import WebSocketServerProtocol

from .protocol import Message, AgentIdentity
from .routing import SemanticRouter


@dataclass
class ConnectedAgent:
    """An agent connected to the broker."""
    websocket: WebSocketServerProtocol
    identity: AgentIdentity
    subscriptions: Set[str] = field(default_factory=set)
    last_heartbeat: float = field(default_factory=lambda: asyncio.get_event_loop().time())


class Broker:
    """AgentMesh message broker."""
    
    def __init__(self, host: str = "localhost", port: int = 8080):
        self.host = host
        self.port = port
        self.agents: Dict[str, ConnectedAgent] = {}
        self.router = SemanticRouter()
        self.server = None
    
    async def start(self):
        """Start the broker server."""
        self.server = await websockets.serve(
            self._handle_connection,
            self.host,
            self.port,
        )
        print(f"🚀 AgentMesh broker running on ws://{self.host}:{self.port}")
        await self.server.wait_closed()
    
    async def stop(self):
        """Stop the broker server."""
        if self.server:
            self.server.close()
            await self.server.wait_closed()
        print("👋 Broker stopped")
    
    async def _handle_connection(self, websocket: WebSocketServerProtocol, path: str):
        """Handle a new WebSocket connection."""
        agent_id = None
        try:
            async for message in websocket:
                data = json.loads(message)
                msg_type = data.get("type")
                
                if msg_type == "register":
                    agent_id = await self._handle_register(websocket, data)
                elif msg_type == "heartbeat":
                    await self._handle_heartbeat(data)
                elif msg_type == "publish":
                    await self._handle_publish(data)
                elif msg_type == "send":
                    await self._handle_send(data)
                elif msg_type == "query":
                    await self._handle_query(data)
                elif msg_type == "subscribe":
                    await self._handle_subscribe(agent_id, data)
                    
        except websockets.exceptions.ConnectionClosed:
            pass
        finally:
            if agent_id and agent_id in self.agents:
                del self.agents[agent_id]
                print(f"👋 Agent '{agent_id}' disconnected")
    
    async def _handle_register(self, websocket: WebSocketServerProtocol, 
                               data: dict) -> Optional[str]:
        """Handle agent registration."""
        agent_data = data.get("agent", {})
        identity = AgentIdentity(
            agent_id=agent_data.get("agent_id", ""),
            name=agent_data.get("name", "unknown"),
            capabilities=[],
            metadata=agent_data.get("metadata", {}),
        )
        
        agent = ConnectedAgent(
            websocket=websocket,
            identity=identity,
        )
        
        self.agents[identity.agent_id] = agent
        self.router.register_agent(identity)
        
        print(f"✅ Agent '{identity.name}' ({identity.agent_id}) registered")
        
        # Send acknowledgment
        await websocket.send(json.dumps({
            "type": "registered",
            "agent_id": identity.agent_id,
        }))
        
        return identity.agent_id
    
    async def _handle_heartbeat(self, data: dict):
        """Handle agent heartbeat."""
        agent_id = data.get("agent_id")
        if agent_id in self.agents:
            self.agents[agent_id].last_heartbeat = asyncio.get_event_loop().time()
    
    async def _handle_publish(self, data: dict):
        """Handle a broadcast message."""
        payload = data.get("payload", {})
        message = Message.from_dict(payload)
        
        # Broadcast to all connected agents except sender
        sender_id = message.source.agent_id if message.source else None
        
        for agent_id, agent in self.agents.items():
            if agent_id != sender_id:
                try:
                    await agent.websocket.send(json.dumps({
                        "type": "event",
                        **message.to_dict(),
                    }))
                except Exception as e:
                    print(f"❌ Failed to send to {agent_id}: {e}")
    
    async def _handle_send(self, data: dict):
        """Handle a direct message."""
        payload = data.get("payload", {})
        message = Message.from_dict(payload)
        target_id = message.target_agent_id
        
        if target_id and target_id in self.agents:
            try:
                await self.agents[target_id].websocket.send(json.dumps({
                    "type": "message",
                    "payload": message.to_dict(),
                }))
            except Exception as e:
                print(f"❌ Failed to send to {target_id}: {e}")
    
    async def _handle_query(self, data: dict):
        """Handle a capability-based query."""
        payload = data.get("payload", {})
        message = Message.from_dict(payload)
        capabilities = message.target_capabilities
        
        # Find agents with matching capabilities
        matching_agents = self.router.find_agents(capabilities)
        
        for agent_id in matching_agents:
            if agent_id in self.agents:
                try:
                    await self.agents[agent_id].websocket.send(json.dumps({
                        "type": "query",
                        "payload": message.to_dict(),
                    }))
                except Exception as e:
                    print(f"❌ Failed to query {agent_id}: {e}")
    
    async def _handle_subscribe(self, agent_id: Optional[str], data: dict):
        """Handle event subscription."""
        if not agent_id or agent_id not in self.agents:
            return
        
        events = data.get("events", [])
        self.agents[agent_id].subscriptions.update(events)
        
        await self.agents[agent_id].websocket.send(json.dumps({
            "type": "subscribed",
            "events": list(self.agents[agent_id].subscriptions),
        }))
    
    def get_agent_list(self) -> List[dict]:
        """Get list of connected agents."""
        return [
            {
                "agent_id": agent_id,
                "name": agent.identity.name,
                "capabilities": [c.name for c in agent.identity.capabilities],
            }
            for agent_id, agent in self.agents.items()
        ]
