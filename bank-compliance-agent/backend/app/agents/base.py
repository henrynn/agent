from __future__ import annotations

from typing import Literal

from pydantic import BaseModel


class AgentCapability(BaseModel):
    name: str
    description: str


class AgentDescriptor(BaseModel):
    agent_name: str
    role: Literal["watch", "reasoning", "conflict", "mapping", "assessment", "alerting"]
    capabilities: list[AgentCapability]
