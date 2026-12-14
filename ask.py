"""Runs the agent and a throwaway client together in one Bureau, asks one
question over the chat protocol, prints the reply and exits. No network or
Agentverse account needed.

    AGENT_SEED="anything long" python ask.py "Philips air fryer 423601"
"""
import os
import sys
from datetime import datetime, timezone
from uuid import uuid4

from uagents import Agent, Bureau, Context
from uagents_core.contrib.protocols.chat import ChatAcknowledgement, ChatMessage, TextContent

from agent import agent as service

question = " ".join(sys.argv[1:]) or "Philips air fryer 423601"

client = Agent(name="asker", seed="service-distance local test client",
               enable_agent_inspector=False, publish_agent_details=False, report_events=False)


@client.on_event("startup")
async def ask(ctx: Context):
    await ctx.send(service.address, ChatMessage(msg_id=uuid4(), timestamp=datetime.now(timezone.utc),
                                                content=[TextContent(text=question)]))


@client.on_message(ChatMessage)
async def got(ctx: Context, sender: str, msg: ChatMessage):
    print("".join(c.text for c in msg.content if isinstance(c, TextContent)), flush=True)
    os._exit(0)


@client.on_message(ChatAcknowledgement)
async def ack(ctx: Context, sender: str, msg: ChatAcknowledgement):
    pass


if __name__ == "__main__":
    bureau = Bureau(port=8010)
    bureau.add(service)
    bureau.add(client)
    bureau.run()
