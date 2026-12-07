import asyncio
import os

import httpx
from dotenv import load_dotenv
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

load_dotenv()

MEKO_URL = "https://mcp.mekodata.ai/mcp"
MEKO_TOKEN = os.getenv("mko_tkn")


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
                    print(f"Name: {tool.name}")
                    print(f"Description: {tool.description}")

                    if hasattr(tool, "inputSchema"):
                        print(f"Schema: {tool.inputSchema}")


if __name__ == "__main__":
    asyncio.run(main())