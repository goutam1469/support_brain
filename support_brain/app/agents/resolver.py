'''
This file defines the resolver agent.
It takes the triage result and answers the ticket: 
1. reuse : LLm gets the stored fix and adapts it to new ticket
2. investigate : no memory to use, llm answers from scratch
'''
import os
from google import genai
from google.genai import types
from dotenv import load_dotenv
from pydantic import BaseModel
from typing import Literal
from app.store.base import ContextStore
from app.agents.triage import TriageResult
from pathlib import Path

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
model = "gemini-3.5"
client = genai.Client(api_key=api_key)
PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "resolver.txt"

class ResolverResult(BaseModel):
    answer: str
    source: Literal["memory", "fresh"]
    used_fix_id: str | None=None

def _ask(prompt: str) -> tuple[str, int, int]:
    response = client.models.generate_content(
                model = model,
                contents = prompt,
                config = types.GenerateContentConfig(
                    system_instruction = "you are a resolver agent.",
                    temperature = 0.2,
                ),
            )
    usage = response.usage.metadata
    print(usage)

    input_tokens = usage.prompt_token_count
    output_tokens = usage.candidates_token_count

    return response.text, input_tokens, output_tokens

def resolve(ticket_id: str, ticket_text: str, triage_result: TriageResult, store: ContextStore) -> ResolverResult:
    
    if triage_result.route == "reuse":

        prompt_template = PROMPT_PATH.read_text(encoding="utf-8")

        prompt = prompt_template.format(
            resolution = triage_result.match.resolution,
            ticket_text = ticket_text,
        )
        answer, input_tokens, output_tokens = _ask(prompt)
        store.log_trace(
            ticket_id,
            "resolver",
            {
                "route": "reuse",
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
            },
        )
        return ResolverResult(
            answer = answer.text,
            source = "memory",
            used_fix_id = triage_result.match.ticket_id
        )
    else :
        store.log_trace(
            ticket_id,
            "resolver",
            {
                "route": "investigate",
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
            },
        )
        return ResolverResult(
            answer = "No match found. write code for investigation",
            source = "fresh",
            used_fix_id=None
        )