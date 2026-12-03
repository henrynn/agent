# 🤖 Agent

**Production-grade AI agents on Azure: orchestration, identity, observability, web grounding.**
AI Agent 工程化实践：编排、鉴权、可观测性、搜索接入与多智能体协作。

[← Back to profile](https://github.com/henrynn) · Topics: [Agent](https://github.com/henrynn/agent) · [Audio](https://github.com/henrynn/audio) · [Video](https://github.com/henrynn/video) · [LLM](https://github.com/henrynn/llm)

## Projects

| Project | What it is | Stack | Status |
|---|---|---|---|
| [bank-compliance-agent](./bank-compliance-agent) | Multi-agent platform for cross-border investment compliance: regulatory monitoring, proposal assessment, portfolio impact alerts, human review | Python, FastAPI, Microsoft Agent Framework, React, Bicep | ✅ Runnable |
| [hybrid-agent-openclaw](./hybrid-agent-openclaw) | Hybrid OpenClaw runtime: local and Azure Container Apps execution with a handoff orchestrator | OpenClaw, Node.js, Container Apps | 🧪 Experimental |
| [ghcopilot-hybrid-orch](./ghcopilot-hybrid-orch) | GitHub Copilot SDK hybrid orchestrator: local MCP orchestrator, cloud agent, checkpoint/memory handoff | TypeScript, MCP, Copilot SDK | 🧪 Experimental |
| [computer-use](./computer-use) | Agent harness for computer control: GUI vision, browser automation and terminal execution compared, with benchmarks | Node.js | 🧪 Experimental |
| [agent-auth](./agent-auth) | Identity and auth patterns for agents, including Microsoft account federated auth design | Node.js, Docker, Entra ID | ✅ Runnable |
| [observability-appinsights](./observability-appinsights) | End-to-end tracing for agent apps with Application Insights and OpenTelemetry | C#, OpenTelemetry, Bicep | ✅ Runnable |
| [web-search-benchmark](./web-search-benchmark) | Grounding with Bing vs Web Search Tool vs Web IQ: integration guide and performance benchmark | Python, Azure AI Foundry | ✅ Runnable |
| [autogen-multi-agent](./autogen-multi-agent) | Multi-role collaboration with AutoGen (planner, engineer, scientist, critic) | Python, AutoGen | 📦 Archived |

Status: ✅ Runnable · 🧪 Experimental · 📦 Archived

## Conventions

- Each project folder has its own `README.md` with setup and usage instructions.
- Secrets are never committed. Copy `.env.sample` / `.env.example` to `.env` and fill in your own values.
- Infrastructure is defined as code (Bicep) where applicable.

## License

[MIT](./LICENSE)
