'''
This file contains a `Fix` model for what gets saved after a ticket 
is solved. 
For starters : ticket_id, category, issue_description, resolution
`Hit` model and a `score`: float 
the `Hit` model essentially checks the similarity of Fix and the query

The triage agent reads the score to decide whether to reuse the fix or 
investigate.
'''

from abc import ABC, abstractmethod
from datetime import datetime
from pydantic import BaseModel, Field

class Fix(BaseModel):
    ticket_id: str
    category: str
    issue_description: str
    resolution: str
    verified_by: str = "unverified"
    created_at: datetime = Field(default_factory=datetime.now)

class Hit(BaseModel):
    fix: Fix
    score: float

class ContextStore(ABC):
    @abstractmethod
    def search(self, query: str, limit: int=3) -> list[Hit]:
        pass
    
    @abstractmethod
    def write_fix(self, fix: Fix) -> str:
        pass
    
    @abstractmethod
    def log_trace(self, ticket_id: str, step: str, data: dict) -> None:
        pass
