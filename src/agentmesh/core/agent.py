"""Base Agent class for AgentMesh."""

import asyncio
import json
import websockets
from typing import Callable, Dict, List, Optional, Any
from dataclasses import dataclass, field
import uuid

from .protocol import AgentIdentity, Capability, Message, MessageType, Event, Priority


@dataclass
class AgentConfig:
    """Configuration for an AgentMesh agent."""
    name: str
    capabilities: List[Capability] = field(default_factory=list)
    broker_url: str = "ws://localhost:8080"
    auto_reconnect: bool = True
    reconnect_delay: float = 5.0
    heartbeat_interval: float = 30.0


class Agent:
    """An agent in the AgentMesh network."""
    
    def __init__(self, config: Optional[AgentConfig] = None, **kwargs):
        if config:
            self.config = config
        else:
            self.config = AgentConfig(**kwargs)
        
        self.agent_id = str(uuid.uuid4())
        self.identity = AgentIdentity(
            agent_id=self.agent_id,
            name=self.config.name,
            capabilities=self.config.capabilities,
        )
        
        self._websocket: Optional[websockets.WebSocketClientProtocol] = None
        self._handlers: Dict[str, List[Callable]] = {}
        self._connected = False
        self._reconnect_task: Optional[asyncio.Task] = None
        self._heartbeat_task: Optional[asyncio.Task] = None
    
    def on_event(self, event_name: str):
        """Decorator to register an event handler."""
        def decorator(func: Callable):
            if event_name not in self._handlers:
                self._handlers[event_name] = []
            self._handlers[event_name].append(func)
            return func
        return decorator
    
    async def connect(self):
        """Connect to the AgentMesh broker."""
        try:
            self._websocket = await websockets.connect(self.config.broker_url)
            self._connected = True
            
            # Register with broker
            register_msg = {
                "type": "register",
                "agent": self.identity.to_dict(),
            }
            await self._websocket.send(json.dumps(register_msg))
            
            # Start heartbeat and message listener
            self._heartbeat_task = asyncio.create_task(self._heartbeat())
            asyncio.create_task(self._listen())
            
            print(f"✅ Agent '{self.config.name}' connected to mesh")
            
        except Exception as e:
            print(f"❌ Connection failed: {e}")
            if self.config.auto_reconnect:
                self._reconnect_task = asyncio.create_task(self._reconnect())
    
    async def disconnect(self):
        """Disconnect from the broker."""
        self._connected = False
        
        if self._heartbeat_task:
            self._heartbeat_task.cancel()
        
        if self._reconnect_task:
            self._reconnect_task.cancel()
        
        if self._websocket:
            await self._websocket.close()
        
        print(f"👋 Agent '{self.config.name}' disconnected")
    
    async def _reconnect(self):
        """Attempt to reconnect to the broker."""
        while not self._connected and self.config.auto_reconnect:
            print(f"🔄 Reconnecting in {self.config.reconnect_delay}s...")
            await asyncio.sleep(self.config.reconnect_delay)
            await self.connect()
    
    async def _heartbeat(self):
        """Send periodic heartbeats to the broker."""
        while self._connected:
            try:
                if self._websocket:
                    await self._websocket.send(json.dumps({
                        "type": "heartbeat",
                        "agent_id": self.agent_id,
                    }))
                await asyncio.sleep(self.config.heartbeat_interval)
            except Exception:
                break
    
    async def _listen(self):
        """Listen for incoming messages."""
        try:
            async for message in self._websocket:
                data = json.loads(message)
                await self._handle_message(data)
        except websockets.exceptions.ConnectionClosed:
            self._connected = False
            if self.config.auto_reconnect:
                self._reconnect_task = asyncio.create_task(self._reconnect())
    
    async def _handle_message(self, data: Dict[str, Any]):
        """Handle an incoming message."""
        msg_type = data.get("type")
        
        if msg_type == "event":
            msg = Message.from_dict(data)
            if msg.event:
                await self._trigger_handlers(msg.event.name, msg.event)
        elif msg_type == "message":
            msg = Message.from_dict(data.get("payload", {}))
            if msg.event:
                await self._trigger_handlers(msg.event.name, msg.event)
    
    async def _trigger_handlers(self, event_name: str, event: Event):
        """Trigger all handlers for an event."""
        handlers = self._handlers.get(event_name, [])
        for handler in handlers:
            try:
                if asyncio.iscoroutinefunction(handler):
                    await handler(event)
                else:
                    handler(event)
            except Exception as e:
                print(f"❌ Handler error for '{event_name}': {e}")
    
    async def publish(self, event_name: str, data: Dict[str, Any], 
                      priority: Priority = Priority.NORMAL):
        """Publish an event to the mesh."""
        if not self._connected or not self._websocket:
            raise ConnectionError("Not connected to broker")
        
        event = Event(name=event_name, data=data)
        message = Message(
            source=self.identity,
            message_type=MessageType.BROADCAST,
            event=event,
            priority=priority,
        )
        
        await self._websocket.send(json.dumps({
            "type": "publish",
            "payload": message.to_dict(),
        }))
    
    async def send_to(self, target_agent_id: str, event_name: str, 
                      data: Dict[str, Any], priority: Priority = Priority.NORMAL):
        """Send a message to a specific agent."""
        if not self._connected or not self._websocket:
            raise ConnectionError("Not connected to broker")
        
        event = Event(name=event_name, data=data)
        message = Message(
            source=self.identity,
            target_type="direct",
            target_agent_id=target_agent_id,
            message_type=MessageType.EVENT,
            event=event,
            priority=priority,
        )
        
        await self._websocket.send(json.dumps({
            "type": "send",
            "payload": message.to_dict(),
        }))
    
    async def query(self, capabilities: List[str], event_name: str, 
                    data: Dict[str, Any], timeout: float = 10.0) -> List[Message]:
        """Query agents by capability and wait for responses."""
        if not self._connected or not self._websocket:
            raise ConnectionError("Not connected to broker")
        
        event = Event(name=event_name, data=data)
        message = Message(
            source=self.identity,
            target_type="semantic",
            target_capabilities=capabilities,
            message_type=MessageType.QUERY,
            event=event,
        )
        
        await self._websocket.send(json.dumps({
            "type": "query",
            "payload": message.to_dict(),
        }))
        
        # Wait for responses
        # Simplified - in production, use a proper response collector
        await asyncio.sleep(timeout)
        return []
    
    def run(self):
        """Run the agent (blocking)."""
        asyncio.run(self.connect())
        try:
            asyncio.get_event_loop().run_forever()
        except KeyboardInterrupt:
            asyncio.run(self.disconnect())
