import json

import httpx
from langsmith import traceable

from app.config import settings


@traceable(run_type="llm", name="ollama_chat")
def chat_json(system: str, user: str, schema: dict) -> dict:
    """Ask the local model for a reply that matches a JSON schema."""
    response = httpx.post(
        f"{settings.ollama_url}/api/chat",
        json={
            "model": settings.llm_model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "format": schema,
            "stream": False,
            "options": {"temperature": 0, "num_ctx": 4096, "num_predict": 700},
        },
        timeout=600,  # CPU inference is slow
        trust_env=False,
    )
    response.raise_for_status()
    # Raises ValueError if the model was cut off mid-JSON.
    return json.loads(response.json()["message"]["content"])
