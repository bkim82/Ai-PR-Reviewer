import os
from google import genai

def gemini_review(prompt: str, model: str = "gemini-3-flash-preview") -> str:
    # Gemini client reads GEMINI_API_KEY automatically from env
    client = genai.Client()

    resp = client.models.generate_content(
        model=model,
        contents=prompt,
    )

    return resp.text or ""