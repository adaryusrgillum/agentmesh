"""Simple multi-agent pipeline example."""

import asyncio
from agentmesh import Agent, AgentConfig, Capability


async def main():
    # Create agents
    coder_config = AgentConfig(
        name="coder",
        capabilities=[Capability("code", "Write code")],
        broker_url="ws://localhost:8080",
    )
    
    tester_config = AgentConfig(
        name="tester",
        capabilities=[Capability("test", "Run tests")],
        broker_url="ws://localhost:8080",
    )
    
    coder = Agent(coder_config)
    tester = Agent(tester_config)
    
    # Set up handlers
    @coder.on_event("test.request")
    async def handle_test_request(event):
        print(f"🧪 Tester received: {event.data}")
        await tester.publish("test.complete", {"status": "passed"})
    
    @tester.on_event("code.complete")
    async def handle_code_complete(event):
        print(f"✅ Code complete: {event.data}")
        await tester.send_to(
            event.data.get("agent_id"),
            "test.request",
            {"files": event.data.get("files", [])}
        )
    
    # Connect both agents
    await asyncio.gather(
        coder.connect(),
        tester.connect(),
    )
    
    # Simulate: Coder writes code
    await coder.publish("code.complete", {
        "files": ["app.py", "models.py"],
        "lines": 150,
    })
    
    # Keep running
    await asyncio.sleep(10)
    
    await coder.disconnect()
    await tester.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
