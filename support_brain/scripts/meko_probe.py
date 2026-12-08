'''
Write one helper that takes the session, a tool name and an arguments dict, then:

times the call,
prints the tool name and the elapsed time,
prints the raw result, and checks result.isError first,
tries to parse the text content as JSON and returns it (or the raw text if parsing fails).

The result object is a CallToolResult.

'''

import asyncio
import os
import time
from typing import Dict

import httpx
from dotenv import load_dotenv
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from pydantic import BaseModel

load_dotenv()

MEKO_URL = "https://mcp.mekodata.ai/mcp"
MEKO_TOKEN = os.getenv("mko_tkn")
DATAPACK_ID = os.getenv("datapack_id")


class CallToolResult(BaseModel):
    time_taken: float
    tool_name: str
    raw_result: str
    result_error: bool


async def tool_call(
    session: ClientSession,
    tool_name: str,
    args: Dict,
) -> CallToolResult:
    start = time.time()

    try:
        result = await session.call_tool(tool_name, args)
        raw_result = "\n".join(
            block.text
            for block in result.content
            if hasattr(block, "text")
        )
        result_error = bool(result.isError)
    except Exception as exc:
        raw_result = str(exc)
        result_error = True

    print(f"Tool: {tool_name}")
    print(f"Elapsed: {time.time() - start:.2f}s")
    print(f"Raw result: {raw_result}")

    return CallToolResult(
        time_taken=time.time() - start,
        tool_name=tool_name,
        raw_result=raw_result,
        result_error=result_error,
    )


async def main():
    headers = {
        "Authorization": f"Bearer {MEKO_TOKEN}",
        "User-Agent": "support_brain/1.0",
    }

    async with httpx.AsyncClient(headers=headers) as http_client:
        async with streamable_http_client(
            MEKO_URL,
            http_client=http_client,
        ) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                print("Client session initiated")

                tools = await session.list_tools()
                print("Available tools:")
                for tool in tools.tools:
                    print(f"- {tool.name}")


if __name__ == "__main__":
    asyncio.run(main())