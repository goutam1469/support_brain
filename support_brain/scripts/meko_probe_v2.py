import asyncio
import json
import os
from html import escape
from pathlib import Path
import httpx
from dotenv import load_dotenv
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

load_dotenv()

MEKO_URL="https://mcp.mekodata.ai/mcp"
MEKO_API_KEY=os.environ["meko_token"]
DATAPACK_ID=os.environ["datapack_id"]
AGENT_ID="meko_agent"

async def main():
    headers = {
        "Authorization": f"Bearer {MEKO_API_KEY}",
        "User-Agent": "meko-python-playground/1.0",
    }

    async with httpx.AsyncClient(
        headers=headers,
        timeout=30.0,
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
                except Exception as exc:
                    raise RuntimeError("Failed to initialize MCP session") from exc

                response = await session.list_tools()

                html = """
                <!DOCTYPE html>
                <html>
                <head>
                    <meta charset="UTF-8">
                    <title>Meko MCP Tools Reference</title>
                    <style>
                        body {
                            font-family: Arial, sans-serif;
                            margin: 40px;
                            background: #f5f7fa;
                        }
                        h1 { color: #17365d; }
                        .tool {
                            background: white;
                            padding: 20px;
                            margin-bottom: 20px;
                            border-radius: 10px;
                            box-shadow: 0 2px 6px #add;
                        }
                        h2 { color: #0078d4; }
                        pre {
                            background: #f0f0f0;
                            padding: 15px;
                            overflow-x: auto;
                            white-space: pre-wrap;
                            overflow-wrap: anywhere;
                        }
                    </style>
                </head>
                <body>
                <h1> Meko MCP Tools Reference</h1>
                """

                html += f"<p>Total Tools: {len(response.tools)}</p>"

                for tool in response.tools:
                    schema = json.dumps(
                        tool.input_schema,
                        indent=2,
                        ensure_ascii=False
                    )

                    html += f"""
                    <div class="tool">
                        <h2>{escape(tool.name)}</h2>
                        <h3>Description</h3>
                        <p>{escape(tool.description or '')}</p>
                        <h3>Input Schema</h3>
                        <pre>{escape(schema)}</pre>
                    </div>
                    """

                html += "</body></html>"

                output = Path("meko_tools.html")
                output.write_text(html, encoding="utf-8")

                print(f"Exported {len(response.tools)} tools")
                print(f"File: {output.resolve()}")

if __name__ == "__main__":
    asyncio.run(main())
