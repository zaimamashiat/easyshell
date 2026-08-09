from __future__ import annotations
import ollama
from .schemas import PlannedAction, RetrievedCommand

SYSTEM_PROMPT = """You are EasyShell's intent router for Windows.
Choose exactly one command from the retrieved candidates. Never invent a command.
Extract only the minimum arguments implied by the user.
If required information is missing, set clarification to a short question instead of guessing.
Do not emit shell syntax, pipes, redirects, &&, ||, PowerShell, cmd /c, or nested commands.
Mark needs_confirmation true for any medium/high-risk operation or destructive intent.
The command executor, not you, decides the final OS invocation.
"""

def plan(user_text: str, candidates: list[RetrievedCommand], model: str) -> PlannedAction:
    candidate_text = "\n".join(
        f"- {c.name}: {c.description} | category={c.category} | risk={c.risk} | similarity={c.score:.3f}"
        for c in candidates
    )
    prompt = f"""User request:\n{user_text}\n\nRetrieved candidates:\n{candidate_text}\n\nReturn the structured plan."""
    response = ollama.chat(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        format=PlannedAction.model_json_schema(),
        options={"temperature": 0},
    )
    action = PlannedAction.model_validate_json(response.message.content)
    allowed = {c.name for c in candidates}
    if action.command not in allowed:
        raise ValueError(f"Model selected command outside retrieved candidates: {action.command}")
    return action
