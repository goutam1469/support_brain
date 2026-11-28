'''
This file defines the resolver agent.
It takes the triage result and answers the ticket: 
1. reuse : LLm gets the stored fix and adapts it to new ticket
2. investigate : no memory to use, llm answers from scratch
'''
import os
from google.genai import genai
from dotenv import load_dotenv
from pydantic import BaseModel
from typing import Literal
from app.agents.triage import triage
from app.store.base import ContextStore
from pathlib import types

api_key = os.getenv("API_KEY")
model = "gemini-3.5-flash"

class ResolverResult(BaseModel):
    answer: str
    source: Literal["memory", "fresh"]
    used_fix_id: str | None=None

def resolve(ticket_id: str, ticket_text: str, triage_result, store: ContextStore):
    client = genai.Client(api_key=api_key)
    reponse = client.models.generate_content(
        model = model,
        content = ticket_text,
        config = types.GenerateContentConfig(
            system_instruction = "you are a resolver agent.",
            temperature = 0.2,
            response_mime_type = "application/json",
        ),
    )
    
