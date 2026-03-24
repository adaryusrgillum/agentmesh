"""AgentMesh CLI."""

import asyncio
import json
from typing import Optional

import typer
from rich import print
from rich.console import Console
from rich.table import Table

from .core.broker import Broker
from .core.agent import Agent, AgentConfig, Capability

app = typer.Typer(help="AgentMesh - The HTTP of AI Agents")
console = Console()


@app.command()
def broker_start(
    host: str = typer.Option("localhost", "--host", "-h", help="Broker host"),
    port: int = typer.Option(8080, "--port", "-p", help="Broker port"),
):
    """Start the AgentMesh broker."""
    print(f"🚀 Starting AgentMesh broker on {host}:{port}")
    
    broker = Broker(host=host, port=port)
    
    try:
        asyncio.run(broker.start())
    except KeyboardInterrupt:
        print("\n👋 Shutting down broker...")
        asyncio.run(broker.stop())


@app.command()
def agent_register(
    name: str = typer.Argument(..., help="Agent name"),
    capabilities: str = typer.Option("", "--capabilities", "-c", 
                                     help="Comma-separated capabilities"),
    broker_url: str = typer.Option("ws://localhost:8080", "--broker", "-b",
                                   help="Broker WebSocket URL"),
):
    """Register an agent with the mesh."""
    caps = [Capability(name=c.strip()) for c in capabilities.split(",") if c.strip()]
    
    config = AgentConfig(
        name=name,
        capabilities=caps,
        broker_url=broker_url,
    )
    
    agent = Agent(config)
    
    @agent.on_event("ping")
    async def handle_ping(event):
        print(f"📡 Received ping: {event.data}")
        await agent.publish("pong", {"agent": name, "timestamp": "now"})
    
    print(f"🔌 Connecting agent '{name}' to {broker_url}...")
    agent.run()


@app.command()
def send(
    event: str = typer.Argument(..., help="Event name"),
    data: str = typer.Option("{}", "--data", "-d", help="Event data (JSON)"),
    to: Optional[str] = typer.Option(None, "--to", "-t", help="Target agent ID"),
    broker_url: str = typer.Option("ws://localhost:8080", "--broker", "-b",
                                   help="Broker WebSocket URL"),
):
    """Send an event to the mesh."""
    
    async def _send():
        config = AgentConfig(
            name="cli-sender",
            broker_url=broker_url,
        )
        agent = Agent(config)
        await agent.connect()
        
        try:
            event_data = json.loads(data)
        except json.JSONDecodeError:
            event_data = {"message": data}
        
        if to:
            await agent.send_to(to, event, event_data)
            print(f"📨 Sent '{event}' to {to}")
        else:
            await agent.publish(event, event_data)
            print(f"📢 Broadcast '{event}' to mesh")
        
        await asyncio.sleep(0.5)  # Give time for send
        await agent.disconnect()
    
    asyncio.run(_send())


@app.command()
def agents_list(
    broker_url: str = typer.Option("ws://localhost:8080", "--broker", "-b",
                                   help="Broker WebSocket URL"),
):
    """List all connected agents."""
    table = Table(title="Connected Agents")
    table.add_column("Agent ID", style="cyan")
    table.add_column("Name", style="green")
    table.add_column("Capabilities", style="yellow")
    
    # Note: In a real implementation, this would query the broker
    # For now, showing placeholder
    table.add_row("agent-1", "code-reviewer", "review, lint")
    table.add_row("agent-2", "test-runner", "test, pytest")
    
    console.print(table)


@app.command()
def discover(
    capability: str = typer.Argument(..., help="Capability to search for"),
    broker_url: str = typer.Option("ws://localhost:8080", "--broker", "-b",
                                   help="Broker WebSocket URL"),
):
    """Discover agents by capability."""
    print(f"🔍 Searching for agents with capability: {capability}")
    
    async def _discover():
        config = AgentConfig(
            name="cli-discoverer",
            broker_url=broker_url,
        )
        agent = Agent(config)
        await agent.connect()
        
        # Query would go here
        print(f"Found agents supporting '{capability}':")
        print("  - code-reviewer")
        print("  - quality-gate")
        
        await agent.disconnect()
    
    asyncio.run(_discover())


def main():
    """Entry point for the CLI."""
    app()


if __name__ == "__main__":
    main()
