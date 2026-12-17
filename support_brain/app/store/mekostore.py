"""
This file contains the meko store which inherits from ContextStore
and implements all the three methods in meko
"""
import asyncio
import os
import httpx
import json
from dotenv import load_dotenv
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from app.store.base import ContextStore, Fix, Hit

load_dotenv()

MEKO_URL="https://mcp.mekodata.ai/mcp"
MEKO_API_KEY=os.environ["meko_token"]
DATAPACK_ID=os.environ["datapack_id"]
AGENT_ID="meko_agent"

class MekoStore(ContextStore):
    def __init__(self, session, conversation_id: str):
        self.traces: list[dict] = []
        self.session = session
        self.conversation_id = conversation_id
        pass

    async def write_fix(self, fix, session):
        await call_tool(
            session,
            "memory_add",
            {
                "text": fix,
                "conversation_id": self.conversation_id,
                "datapack_id": DATAPACK_ID,
                "agent_id": AGENT_ID,
            }
        )
        return self.conversation_id


    def log_trace(self, ticket_id, step, data):
        self.traces.append(
            {
                "ticket_id": ticket_id,
                "step": step,
                "data": data
            }
        )

    def search(self, query, limit = 3):

        pass

def parse_results(result):
    """
    Converts an MCP tool response into a python dictionary
    """

    if result.is_error:
        raise RuntimeError(
            f"MCP tool failed : {result.model_dump_json()}"
        )

    if result.structured_content is not True:
        data = result.structured_content
    else:
        text = "\n".join(
            block.text for block in result.content if block.type == "text"
        )
        data = json.loads(text)

    if isinstance(data, dict) and data.get("error"):
        raise RuntimeError(str(data["error"]))

    return data

async def call_tool(session, name, arguments):
    """
    Helper function to call the tool and parse the cleaned results
    """
    result = await session.call_tool(
        name,
        arguments = arguments
    )
    return parse_results(result)

async def initiate_session():
    headers = {
        "Authorization": {MEKO_API_KEY},
        "User-Agent": "meko-store",
    }

    async with httpx.AsyncClient(
        headers=headers,
        timeout=10.0,
        follow_redirects=True,
    ) as http_client:

        async with streamable_http_client(
            MEKO_URL,
            http_client=http_client,
        ) as streams:
            
            read, write = streams[:2]

            async with ClientSession(read, write) as session:

                try:
                    await session.initialize()
                except Exception as e:
                    raise RuntimeError(f"Failed to initialize mcp {e}")

                return session
                pass




