from dataclasses import dataclass
from typing import Optional

@dataclass
class AIResponse:
    text: str

class AIService:
    async def reply(self, user_text: str, user_name: Optional[str] = None) -> AIResponse:
        """
        AI stub for now.
        Later you can replace internals with OpenAI API call without changing handlers.
        """
        # Very simple "coach-style" stub:
        tips = [
            "Focus on first touch and quick decision-making.",
            "Add 3x10 short sprints (10–20m) after training for acceleration.",
            "Practice finishing: 30 shots (10 inside foot, 10 laces, 10 weak foot).",
            "Recovery matters: sleep 7–9h and drink enough water.",
            "Mental tip: set one micro-goal for the next session (e.g., 5 successful dribbles).",
        ]
        # Basic intent hints
        if "удар" in user_text.lower() or "shot" in user_text.lower():
            base = "For improving your shot:"
        elif "скорост" in user_text.lower() or "speed" in user_text.lower():
            base = "For improving your speed:"
        else:
            base = "Coach tip:"

        name = f"{user_name}, " if user_name else ""
        text = f"{name}{base}\n- {tips[0]}\n- {tips[2]}\n- {tips[3]}\n\nAsk me about: technique, speed, stamina, nutrition, mindset."
        return AIResponse(text=text)

"""
HOW TO CONNECT OPENAI LATER (outline):

1) pip install openai
2) Put OPENAI_API_KEY into .env
3) Replace reply() with OpenAI call and return AIResponse(text=...)

Keep the same method signature to avoid changing handlers.
"""
