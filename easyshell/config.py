import os
from dataclasses import dataclass

@dataclass(frozen=True)
class Settings:
    chat_model: str = os.getenv("EASYSHELL_CHAT_MODEL", "qwen3:4b")
    embed_model: str = os.getenv("EASYSHELL_EMBED_MODEL", "embeddinggemma")
    top_k: int = int(os.getenv("EASYSHELL_TOP_K", "6"))
    allow_mutations: bool = os.getenv("EASYSHELL_ALLOW_MUTATIONS", "false").lower() == "true"

settings = Settings()
