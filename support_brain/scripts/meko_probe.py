"""
scripts/meko_probe.py

One-shot probe of the Meko MCP endpoint. Goal: learn the real response shapes,
timings and behaviours, spending as little one-time quota as possible.

Steps (one call each):
  1. datapack id (from .env)
  2. conversation_create
  3. memory_add
  4. memory_get_by_id
  5. context_search (paraphrase, force_source="memory")
  6. conversation_add_message, then conversation_get(include_messages)
  7. memory_get_all (small page) -> did the trace create extra memories?

Safety nets:
  - Arguments are filtered against each tool's inputSchema, so a wrong guess at
    a parameter name is reported instead of silently wasting quota.
  - If a required argument is missing, the call is SKIPPED (no quota spent).
  - The API key is never printed.
"""

import asyncio
import json
import os
import time
from typing import Any

import httpx
from dotenv import load_dotenv
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

load_dotenv()

MEKO_URL = "https://mcp.mekodata.ai/mcp"
API_KEY = os.getenv("meko_token")
DATAPACK_ID = os.getenv("datapack_id") or os.getenv("DATAPACK_ID")
AGENT_ID = "support_brain"

SEARCH_RETRY_WAIT_S = 20  # one retry if a fresh memory isn't searchable yet

# Filled in by list_tools(): tool name -> inputSchema
SCHEMAS: dict[str, dict] = {}


def require_env() -> None:
    missing = [n for n, v in (("mko_tkn", API_KEY), ("datapack_id", DATAPACK_ID)) if not v]
    if missing:
        raise SystemExit(f"Missing in .env: {', '.join(missing)}")


# ---------------------------------------------------------------- helpers

def attr(obj, *names, default=None):
    for n in names:
        if hasattr(obj, n):
            return getattr(obj, n)
    return default

def shape_args(tool: str, wanted: dict[str, Any]) -> tuple[dict, list[str], list[str]]:
    """Keep only args the tool's schema knows. Returns (args, dropped, missing_required)."""
    schema = SCHEMAS.get(tool) or {}
    props = schema.get("properties")
    if not props:  # no schema info: pass everything through
        return dict(wanted), [], []
    kept = {k: v for k, v in wanted.items() if k in props}
    dropped = [k for k in wanted if k not in props]
    missing = [r for r in schema.get("required", []) if r not in kept]
    return kept, dropped, missing


def find_key(obj: Any, names: tuple[str, ...]) -> Any:
    """Depth-first search for the first value whose key is in `names`."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in names and v not in (None, ""):
                return v
        for v in obj.values():
            hit = find_key(v, names)
            if hit is not None:
                return hit
    elif isinstance(obj, list):
        for v in obj:
            hit = find_key(v, names)
            if hit is not None:
                return hit
    return None


async def call(session: ClientSession, tool: str, wanted: dict[str, Any]) -> Any:
    """
    Time one tool call, print raw output, check isError first.
    Returns parsed JSON if possible, else raw text, else None on skip/error.
    """
    print(f"\n{'=' * 70}\nTOOL: {tool}")
    args, dropped, missing = shape_args(tool, wanted)
    if dropped:
        print(f"  [note] args not in schema, dropped: {dropped}")
    if missing:
        print(f"  [SKIPPED] required args missing: {missing} (no quota spent)")
        print(f"  schema: {json.dumps(SCHEMAS.get(tool), indent=2)}")
        return None

    start = time.perf_counter()
    try:
        result = await session.call_tool(tool, args)
    except Exception as exc:  # transport / timeout / protocol errors
        print(f"  [EXCEPTION after {time.perf_counter() - start:.2f}s] {exc!r}")
        return None
    elapsed = time.perf_counter() - start

    text = "\n".join(b.text for b in result.content if hasattr(b, "text"))
    print(f"  elapsed: {elapsed:.2f}s")

    if attr(result, "is_error", "isError", default=False):
        print(f"  [ERROR RESULT] {text}")
        return None

    structured = attr(result, "structured_content", "structuredContent")
    if structured:
        print(f"  structuredContent: {json.dumps(structured, indent=2, default=str)}")

    print(f"  raw text: {text}")
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return structured or text


def looks_empty(payload: Any) -> bool:
    """Loose check: no payload, or every list found in a dict is empty."""
    if payload in (None, "", [], {}):
        return True
    if isinstance(payload, dict):
        lists = [v for v in payload.values() if isinstance(v, list)]
        return bool(lists) and all(len(v) == 0 for v in lists)
    return False


# ---------------------------------------------------------------- main

async def main() -> None:
    require_env()

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "User-Agent": "support-brain-probe/0.1",
    }
    timeout = httpx.Timeout(120.0, connect=15.0)  # memory_add takes ~10s

    async with httpx.AsyncClient(headers=headers, timeout=timeout) as http_client:
        async with streamable_http_client(MEKO_URL, http_client=http_client) as (
            read_stream,
            write_stream,
            *_,
        ):
            async with ClientSession(
                read_stream,
                write_stream,
                read_timeout_seconds=120,
            ) as session:
                await session.initialize()
                print("Client session initialised")

                # ---- tools + schemas (free) --------------------------------
                tools = await session.list_tools()
                for t in tools.tools:
                    SCHEMAS[t.name] = attr(t, "input_schema", "inputSchema", default=None) or {}
                print(f"{len(SCHEMAS)} tools available")

                wanted_tools = [
                    "conversation_create", "memory_add", "memory_get_by_id",
                    "context_search", "conversation_add_message",
                    "conversation_get", "memory_get_all",
                ]
                for name in wanted_tools:
                    if name not in SCHEMAS:
                        print(f"  [warn] tool not found: {name}")
                        continue
                    s = SCHEMAS[name]
                    print(f"  {name}: props={list(s.get('properties', {}))} "
                          f"required={s.get('required', [])}")

                # ---- step 1: datapack id -----------------------------------
                print(f"\nSTEP 1: datapack_id from .env = {DATAPACK_ID}")

                # ---- step 2: conversation_create ---------------------------
                print("\nSTEP 2: conversation_create")
                conv = await call(session, "conversation_create", {
                    "agent_id": AGENT_ID,
                    "datapack_id": DATAPACK_ID,
                    "title": "support_brain probe",
                })
                conversation_id = find_key(conv, ("conversation_id", "id"))
                print(f"  -> conversation_id: {conversation_id}")

                # ---- step 3: memory_add ------------------------------------
                print("\nSTEP 3: memory_add")
                fix_text = (
                    "ticket_id: PROBE-001\n"
                    "category: Printer\n"
                    "problem: Printer not showing up on Mac after the office "
                    "network change.\n"
                    "resolution: Remove the printer in System Settings > "
                    "Printers & Scanners, re-add it by IP address using the "
                    "IPP protocol, and reset the printing system if it still "
                    "does not appear."
                )
                added = await call(session, "memory_add", {
                    "text": fix_text,
                    "content": fix_text,  # dropped automatically if not in schema
                    "agent_id": AGENT_ID,
                    "datapack_id": DATAPACK_ID,
                    "metadata": {
                        "ticket_id": "PROBE-001",
                        "category": "Printer",
                        "verified_by": "human",
                        "probe": True,
                    },
                })
                memory_id = find_key(added, ("memory_id", "id"))
                print(f"  -> memory_id: {memory_id}")
                t_added = time.perf_counter()

                # ---- step 4: memory_get_by_id ------------------------------
                print("\nSTEP 4: memory_get_by_id (check whether metadata round-trips)")
                if memory_id:
                    await call(session, "memory_get_by_id", {
                        "memory_id": memory_id,
                        "id": memory_id,
                        "agent_id": AGENT_ID,
                        "datapack_id": DATAPACK_ID,
                    })
                else:
                    print("  [skipped] no memory_id parsed from step 3")

                # ---- step 5: context_search (paraphrase) -------------------
                print("\nSTEP 5: context_search with a paraphrase")
                query = "Mac cannot see the office printer"
                search_args = {
                    "query": query,
                    "force_source": "memory",
                    "agent_id": AGENT_ID,
                    "datapack_id": DATAPACK_ID,
                    "limit": 3,
                }
                found = await call(session, "context_search", search_args)
                if looks_empty(found):
                    waited = time.perf_counter() - t_added
                    print(f"  empty after {waited:.0f}s since add; "
                          f"retrying ONCE in {SEARCH_RETRY_WAIT_S}s")
                    await asyncio.sleep(SEARCH_RETRY_WAIT_S)
                    found = await call(session, "context_search", search_args)
                    print(f"  searchable after ~{time.perf_counter() - t_added:.0f}s? "
                          f"{'no' if looks_empty(found) else 'yes'}")
                print("  NOTE: look for score, raw_similarity_score, match_quality, "
                      "agent_hint and the hit shape above.")

                # ---- step 6: conversation_add_message + conversation_get ---
                print("\nSTEP 6: conversation_add_message, then conversation_get")
                if conversation_id:
                    await call(session, "conversation_add_message", {
                        "conversation_id": conversation_id,
                        "agent_id": AGENT_ID,
                        "input": query,
                        "output": "Unverified probe answer: re-add the printer by IP.",
                        "reasoning": "Probe: buffered trace flushed as one message.",
                        "plan": ["triage_search", "resolver_answer", "fix_written"],
                        "metadata": {
                            "ticket_id": "PROBE-001",
                            "triage_score": 0.0,
                            "route": "reuse",
                        },
                    })
                    await call(session, "conversation_get", {
                        "conversation_id": conversation_id,
                        "agent_id": AGENT_ID,
                        "include_messages": True,
                    })
                else:
                    print("  [skipped] no conversation_id parsed from step 2")

                # ---- step 7: memory_get_all --------------------------------
                print("\nSTEP 7: memory_get_all (did the trace create extra memories?)")
                await call(session, "memory_get_all", {
                    "agent_id": AGENT_ID,
                    "datapack_id": DATAPACK_ID,
                    "page_size": 10,
                    "limit": 10,
                })

                print("\nProbe finished. Paste the output (the key is never printed).")


if __name__ == "__main__":
    asyncio.run(main())