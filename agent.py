"""Service Distance as a Fetch.ai uAgent.

Speaks the standard chat protocol, so ASI:One and other agents can hire it,
and also takes a typed ServiceQuery for agents that prefer structure.

    AGENT_SEED="some long secret phrase" python agent.py

With MAILBOX=1 it connects to Agentverse through a mailbox; that step needs
an Agentverse login (see README).
"""
import os
from datetime import datetime, timezone
from uuid import uuid4

from uagents import Agent, Context, Model, Protocol
from uagents_core.contrib.protocols.chat import (
    ChatAcknowledgement,
    ChatMessage,
    EndSessionContent,
    TextContent,
    chat_protocol_spec,
)

from service_distance import centres as centres_mod
from service_distance.answer import answer
from service_distance.pins import PinLocator


class ServiceQuery(Model):
    pincode: str
    brand: str
    category: str = ""


class ServiceAnswer(Model):
    text: str


CENTRES = centres_mod.load()
PINS = PinLocator()

agent = Agent(
    name="service-distance",
    seed=os.environ["AGENT_SEED"],
    port=int(os.environ.get("PORT", "8001")),
    mailbox=os.environ.get("MAILBOX") == "1",
    endpoint=None if os.environ.get("MAILBOX") == "1" else [f"http://127.0.0.1:{os.environ.get('PORT', '8001')}/submit"],
    description="Before you buy an appliance: how far is the nearest authorised service centre from your PIN code?",
    publish_agent_details=os.environ.get("MAILBOX") == "1",
    report_events=os.environ.get("MAILBOX") == "1",
    enable_agent_inspector=os.environ.get("MAILBOX") == "1",
    readme_path="AGENT_README.md",
)

chat = Protocol(spec=chat_protocol_spec)
typed = Protocol(name="service-distance", version="0.1.0")


@chat.on_message(ChatMessage)
async def on_chat(ctx: Context, sender: str, msg: ChatMessage):
    await ctx.send(sender, ChatAcknowledgement(acknowledged_msg_id=msg.msg_id, timestamp=datetime.now(timezone.utc)))
    text = " ".join(c.text for c in msg.content if isinstance(c, TextContent))
    if not text:
        return
    reply = answer(text, CENTRES, PINS)
    ctx.logger.info(f"{sender[:16]}...: {text!r}")
    await ctx.send(sender, ChatMessage(
        msg_id=uuid4(),
        timestamp=datetime.now(timezone.utc),
        content=[TextContent(text=reply), EndSessionContent()],
    ))


@chat.on_message(ChatAcknowledgement)
async def on_ack(ctx: Context, sender: str, msg: ChatAcknowledgement):
    pass


@typed.on_message(ServiceQuery, replies=ServiceAnswer)
async def on_query(ctx: Context, sender: str, q: ServiceQuery):
    await ctx.send(sender, ServiceAnswer(text=answer(f"{q.brand} {q.category} {q.pincode}", CENTRES, PINS)))


ON_AGENTVERSE = os.environ.get("MAILBOX") == "1"
agent.include(chat, publish_manifest=ON_AGENTVERSE)
agent.include(typed, publish_manifest=ON_AGENTVERSE)

if __name__ == "__main__":
    agent.run()
