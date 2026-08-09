from typing import Any, Literal
from pydantic import BaseModel, Field

class CommandRecord(BaseModel):
    name: str
    description: str
    category: str = "other"
    risk: Literal["low", "medium", "high"] = "low"
    examples: list[str] = Field(default_factory=list)

class RetrievedCommand(BaseModel):
    name: str
    description: str
    category: str
    risk: str
    score: float

class PlannedAction(BaseModel):
    command: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    confidence: float = Field(ge=0.0, le=1.0)
    reason: str
    needs_confirmation: bool = False
    clarification: str | None = None

class ExecutionResult(BaseModel):
    ok: bool
    command: str
    output: str = ""
    error: str = ""
