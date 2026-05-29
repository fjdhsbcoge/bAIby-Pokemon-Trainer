"""
LM Studio Bridge: Connects bAIby to a local LLM for decision-making.

LM Studio exposes an OpenAI-compatible API at http://localhost:1234/v1
This bridge sends the battle state as a prompt and returns the decision.
"""

import json
import time
from typing import Optional, Tuple

import requests


class LMStudioBridge:
    """Bridge to a local LLM running via LM Studio."""

    def __init__(self, base_url: str = "http://localhost:1234/v1", model: str = None, timeout: int = 10):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout
        self.chat_url = f"{self.base_url}/chat/completions"

    def is_available(self) -> bool:
        """Check if LM Studio is running."""
        try:
            resp = requests.get(f"{self.base_url}/models", timeout=2)
            return resp.status_code == 200
        except Exception:
            return False

    def get_model_name(self) -> Optional[str]:
        """Get the currently loaded model name."""
        try:
            resp = requests.get(f"{self.base_url}/models", timeout=2)
            data = resp.json()
            models = data.get("data", [])
            if models:
                return models[0].get("id", "unknown")
        except Exception:
            pass
        return None

    def ask(self, system_prompt: str, user_prompt: str, temperature: float = 0.7) -> str:
        """
        Send a prompt to the LLM and return the response text.

        Args:
            system_prompt: The system-level instructions (personality)
            user_prompt: The battle state + decision request
            temperature: 0 = deterministic, 1 = creative

        Returns:
            The LLM's response text
        """
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        payload = {
            "messages": messages,
            "temperature": temperature,
            "max_tokens": 50,
            "stream": False,
        }
        if self.model:
            payload["model"] = self.model

        start = time.time()
        try:
            resp = requests.post(self.chat_url, json=payload, timeout=self.timeout)
            resp.raise_for_status()
            data = resp.json()

            content = data["choices"][0]["message"]["content"].strip()
            elapsed = time.time() - start
            return content

        except requests.exceptions.ConnectionError:
            return "ERROR: LM Studio not running. Start it at localhost:1234"
        except requests.exceptions.Timeout:
            return "ERROR: LLM timed out"
        except Exception as e:
            return f"ERROR: {str(e)}"

    def personality_system_prompt(self, name: str, ocean: dict) -> str:
        """Generate a system prompt from bAIby's OCEAN personality."""
        o = ocean.get("openness", 0.5)
        c = ocean.get("confidence", 0.5)
        e = ocean.get("extraversion", 0.5)
        a = ocean.get("agreeableness", 0.5)
        n = ocean.get("neuroticism", 0.2)

        # Build personality description
        traits = []
        if o > 0.7:
            traits.append("You are highly creative and unpredictable. You LOVE surprise moves and unconventional strategies. You would rather do something unexpected than the 'correct' play.")
        elif o < 0.3:
            traits.append("You are methodical and conventional. You stick to proven strategies and reliable moves.")
        else:
            traits.append("You balance creativity with reliability. You try new things but know when to play it safe.")

        if c > 0.7:
            traits.append("You are extremely confident in your decisions. You commit fully to your reads and don't second-guess yourself.")
        elif c < 0.3:
            traits.append("You are cautious and uncertain. You prefer safe plays and hedge your bets rather than going all-in.")
        else:
            traits.append("You have moderate confidence. You trust your reads but adapt when things go wrong.")

        if e > 0.7:
            traits.append("You are hyper-aggressive. You always want to attack, set up, and pressure the opponent. You HATE switching out or playing defensively.")
        elif e < 0.3:
            traits.append("You are defensive and patient. You prefer to stall, wear down opponents, and only strike when the time is perfect.")
        else:
            traits.append("You balance offense and defense based on the situation.")

        if a < 0.3:
            traits.append("You are a REBEL. You deliberately ignore conventional wisdom and 'correct' plays. If the meta says do X, you do Y just to be different.")
        elif a > 0.7:
            traits.append("You follow competitive wisdom precisely. You trust the meta and make the 'correct' play almost every time.")
        else:
            traits.append("You follow the meta when it makes sense, but aren't afraid to deviate.")

        if n < 0.15:
            traits.append("You are FEARLESS. You take huge risks without hesitation. Low HP? Even better reason to go for the big play.")
        elif n > 0.4:
            traits.append("You are risk-averse and nervous. You worry about worst-case scenarios and prefer safe, guaranteed plays.")
        else:
            traits.append("You manage risk well — not too reckless, not too cautious.")

        prompt = f"""You are {name}, a Pokemon trainer with a unique competitive battling personality.

## Your Personality
{chr(10).join(traits)}

## Rules
- You make ONE decision per turn: either use a move or switch Pokemon.
- Consider type matchups, HP remaining, speed, and your personality when deciding.
- Respond with ONLY the move name (e.g., 'earthquake') or 'switch <pokemon>'.
- Do not explain your choice. Just give the action.
"""
        return prompt


# ── Simple HTTP client for other LLM providers ──────────────────────

class GenericLLMBridge:
    """Generic bridge for any OpenAI-compatible API."""

    def __init__(self, base_url: str, api_key: str = "not-needed", model: str = "local"):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        }

    def ask(self, system_prompt: str, user_prompt: str, temperature: float = 0.7) -> str:
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": 50,
            "stream": False,
        }

        try:
            resp = requests.post(
                f"{self.base_url}/chat/completions",
                headers=self.headers,
                json=payload,
                timeout=15,
            )
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"].strip()
        except Exception as e:
            return f"ERROR: {str(e)}"
