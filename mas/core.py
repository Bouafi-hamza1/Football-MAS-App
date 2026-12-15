"""Minimal deterministic tick-based multi-agent framework.

Messages sent during tick t are delivered at the start of tick t+1. Receivers may be an agent
name, "role:<role>" (all agents of a role) or "*" (everyone except the sender).
Performatives follow FIPA-ACL naming: cfp, propose, accept, reject, inform, request.
"""
from __future__ import annotations

import random
from dataclasses import dataclass


@dataclass
class Message:
    sender: str
    receiver: str
    performative: str
    content: dict
    tick: int = 0


class Agent:
    role = "agent"

    def __init__(self, name: str) -> None:
        self.name = name
        self.inbox: list[Message] = []
        self.env: "Environment | None" = None

    def send(self, receiver: str, performative: str, **content) -> None:
        assert self.env is not None, "agent is not registered"
        self.env.post(Message(self.name, receiver, performative, content, self.env.tick))

    def drain(self) -> list[Message]:
        msgs, self.inbox = self.inbox, []
        return msgs

    def step(self, tick: int) -> None:  # override
        self.drain()


class Environment:
    def __init__(self, seed: int = 0) -> None:
        self.rng = random.Random(seed)
        self.agents: dict[str, Agent] = {}
        self.tick = 0
        self.history: list[Message] = []
        self._pending: list[Message] = []

    def register(self, agent: Agent) -> Agent:
        if agent.name in self.agents:
            raise ValueError(f"Duplicate agent name: {agent.name}")
        agent.env = self
        self.agents[agent.name] = agent
        return agent

    def post(self, msg: Message) -> None:
        self._pending.append(msg)

    def _targets(self, msg: Message) -> list[Agent]:
        if msg.receiver == "*":
            return [a for n, a in self.agents.items() if n != msg.sender]
        if msg.receiver.startswith("role:"):
            role = msg.receiver[5:]
            return [a for a in self.agents.values() if a.role == role and a.name != msg.sender]
        if msg.receiver not in self.agents:
            raise KeyError(f"Unknown receiver: {msg.receiver}")
        return [self.agents[msg.receiver]]

    def step(self) -> None:
        self.tick += 1
        delivering, self._pending = self._pending, []
        for m in delivering:
            self.history.append(m)
            for a in self._targets(m):
                a.inbox.append(m)
        for a in list(self.agents.values()):
            a.step(self.tick)

    def run(self, ticks: int) -> None:
        for _ in range(ticks):
            self.step()
