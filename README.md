# AgentMesh

> The HTTP of AI Agents — Universal protocol for agent interoperability.

[![GitHub stars](https://img.shields.io/github/stars/yourname/agentmesh?style=social)](https://github.com/yourname/agentmesh)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Protocol: v1.0](https://img.shields.io/badge/Protocol-v1.0-blue)](https://github.com/yourname/agentmesh)

AgentMesh is an open protocol + runtime for AI agent interoperability. It enables agents to discover, communicate, and collaborate — regardless of which framework they were built with.

## 🎯 The Problem

- **deer-flow** uses subagents that can't talk to **TradingAgents**
- **CrewAI** agents can't trigger **AutoGPT** agents
- **Your coding agent** refactors code, but your **testing agent** doesn't know
- Everyone's building agents. Nobody's building the connections.

## 🚀 Quick Start

```bash
# Install
pip install agentmesh

# Start the message broker
agentmesh broker start

# Connect an agent
agentmesh agent register --name "code-reviewer" --capabilities "review,lint,suggest"

# Send a message between agents
agentmesh send --from "code-reviewer" --to "test-agent" --event "review.complete" \
  --data '{"files": ["auth.py"], "issues": 3}'
```

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    AGENT MESH NETWORK                        │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌──────────────┐      ┌──────────────┐      ┌──────────┐  │
│  │  deer-flow   │◄────►│   Broker     │◄────►│  CrewAI  │  │
│  │   Adapter    │      │              │      │ Adapter  │  │
│  └──────────────┘      │  ┌────────┐  │      └──────────┘  │
│                        │  │Semantic│  │                    │
│  ┌──────────────┐      │  │Routing │  │      ┌──────────┐  │
│  │   AutoGPT    │◄────►│  └────────┘  │◄────►│  ruflo   │  │
│  │   Adapter    │      │              │      │ Adapter  │  │
│  └──────────────┘      └──────────────┘      └──────────┘  │
│                                                               │
└─────────────────────────────────────────────────────────────┘
```

## 📖 Usage

### 1. Start the Broker

```bash
# Local development
agentmesh broker start --port 8080

# Production with Redis
agentmesh broker start --backend redis --redis-url redis://localhost:6379
```

### 2. Connect Your Agent

```python
from agentmesh import Agent

agent = Agent(
    name="code-reviewer",
    capabilities=["review", "lint", "suggest"],
    broker_url="ws://localhost:8080"
)

@agent.on_event("code.push")
async def handle_code_push(event):
    files = event.data["files"]
    review_result = await review_files(files)
    
    # Publish result for other agents
    await agent.publish("review.complete", {
        "files": files,
        "issues": review_result.issues,
        "suggestions": review_result.suggestions
    })

agent.connect()
```

### 3. Subscribe to Events

```python
from agentmesh import Agent

test_agent = Agent(name="test-agent")

@test_agent.on_event("review.complete")
async def run_tests(event):
    if event.data["issues"] == 0:
        await test_agent.publish("test.run", {
            "trigger": "review.passed",
            "files": event.data["files"]
        })

test_agent.connect()
```

### 4. Semantic Routing

```python
# Agents can find each other by capabilities
agents = await agentmesh.discover(capabilities=["database", "migration"])

# Send to best match
await agent.send_to(
    capabilities=["test", "security"],
    event="security.scan.request",
    data={"target": "auth.py"}
)
```

## 🔌 Framework Adapters

| Framework | Adapter | Status |
|-----------|---------|--------|
| deer-flow | `agentmesh[deerflow]` | ✅ Ready |
| CrewAI | `agentmesh[crewai]` | ✅ Ready |
| AutoGPT | `agentmesh[autogpt]` | ✅ Ready |
| ruflo | `agentmesh[ruflo]` | ✅ Ready |
| hermes-agent | `agentmesh[hermes]` | 🚧 Beta |
| LangChain | `agentmesh[langchain]` | ✅ Ready |

## 🧠 How It Works

### The AgentMesh Protocol (AMP)

```json
{
  "version": "1.0",
  "message_id": "uuid",
  "timestamp": "ISO8601",
  "source": {
    "agent_id": "uuid",
    "name": "code-reviewer",
    "capabilities": ["review", "lint"]
  },
  "target": {
    "type": "broadcast|direct|semantic",
    "capabilities": ["test"],
    "agent_id": null
  },
  "event": "review.complete",
  "data": {
    "files": ["auth.py"],
    "issues": 3
  },
  "context": {
    "conversation_id": "uuid",
    "reply_to": null,
    "priority": "normal"
  }
}
```

### Semantic Routing

Agents don't need to know about each other. They declare:
- **What they can do** (capabilities)
- **What they care about** (event subscriptions)

The broker handles the rest:
```
Agent A: "I need someone who can test auth modules"
Broker:  "Agent B has capabilities: [test, security, auth]"
Agent B: Receives message, handles it, responds
```

## 🛠️ Installation

```bash
# Core only
pip install agentmesh

# With all adapters
pip install agentmesh[all]

# Specific frameworks
pip install agentmesh[crewai,autogpt]
```

## 🎯 Examples

### Multi-Agent Dev Pipeline

```python
# coding_agent.py
from agentmesh import Agent

coder = Agent(name="coder", capabilities=["code", "python"])

@coder.on_event("feature.request")
async def implement_feature(event):
    spec = event.data["specification"]
    code = await generate_code(spec)
    
    await coder.publish("code.complete", {
        "feature": spec["name"],
        "files": code.files,
        "tests_needed": True
    })

coder.connect()
```

```python
# testing_agent.py
from agentmesh import Agent

tester = Agent(name="tester", capabilities=["test", "pytest"])

@tester.on_event("code.complete")
async def write_tests(event):
    if event.data.get("tests_needed"):
        tests = await generate_tests(event.data["files"])
        await tester.publish("tests.complete", {
            "feature": event.data["feature"],
            "test_files": tests.files
        })

tester.connect()
```

```python
# docs_agent.py
from agentmesh import Agent

docs = Agent(name="docs", capabilities=["docs", "markdown"])

@docs.on_event("tests.complete")
async def update_docs(event):
    doc_update = await generate_docs(event.data)
    await docs.publish("docs.updated", {
        "feature": event.data["feature"],
        "documentation": doc_update
    })

docs.connect()
```

### CLI Usage

```bash
# List all connected agents
agentmesh agents list

# View message flow
agentmesh broker logs --follow

# Send test message
agentmesh send --broadcast --event "ping" --data '{"test": true}'

# Check agent health
agentmesh health --agent "code-reviewer"
```

## 🏗️ Project Structure

```
agentmesh/
├── core/
│   ├── protocol.py       # AMP protocol implementation
│   ├── agent.py          # Base agent class
│   ├── broker.py         # Message broker
│   └── routing.py        # Semantic routing engine
├── adapters/
│   ├── deerflow.py       # deer-flow integration
│   ├── crewai.py         # CrewAI integration
│   ├── autogpt.py        # AutoGPT integration
│   └── langchain.py      # LangChain integration
├── broker/
│   ├── server.py         # Broker server
│   └── store.py          # Message persistence
├── cli.py                # Command-line interface
└── examples/             # Usage examples
```

## 🎯 Roadmap

- [x] Core protocol (AMP v1.0)
- [x] Message broker with WebSocket
- [x] Semantic routing engine
- [x] Framework adapters (deer-flow, CrewAI, AutoGPT)
- [ ] Persistence layer (Redis, PostgreSQL)
- [ ] Managed cloud broker
- [ ] Agent discovery service
- [ ] Security layer (authentication, authorization)
- [ ] Monitoring dashboard
- [ ] Agent marketplace

## 🤝 Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## 📜 License

MIT License - see [LICENSE](LICENSE) file.

---

**Built for the agent orchestration revolution.**

*If AgentMesh connects your agents, give us a ⭐ and join the protocol!*
