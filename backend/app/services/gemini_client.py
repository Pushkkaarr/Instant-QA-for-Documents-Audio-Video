from __future__ import annotations

from collections.abc import AsyncIterator

import httpx

from app.utils.text import answer_from_context, summarize_text


class GeminiClient:
    def __init__(self, api_key: str = "", model: str = "gemini-1.5-flash") -> None:
        self.api_key = api_key.strip()
        self.model = model

    async def summarize(self, text: str) -> str:
        if not self.api_key:
            return summarize_text(text)
        prompt = (
            "You are a concise assistant that summarizes uploaded documents.\n"
            "Return a clear 3-5 bullet summary.\n\n"
            f"TEXT:\n{text}"
        )
        response = await self._generate(prompt)
        return response or summarize_text(text)

    async def answer(self, question: str, context: list[str]) -> str:
        if not self.api_key:
            return answer_from_context(question, context)
        joined_context = "\n\n".join(context)
        prompt = (
            "You answer questions using only the provided context.\n"
            "If the context is insufficient, say so briefly.\n\n"
            f"QUESTION:\n{question}\n\nCONTEXT:\n{joined_context}"
        )
        response = await self._generate(prompt)
        return response or answer_from_context(question, context)

    async def stream_answer(self, question: str, context: list[str]) -> AsyncIterator[str]:
        answer = await self.answer(question, context)
        words = answer.split()
        if not words:
            return
        chunk_size = 16
        for index in range(0, len(words), chunk_size):
            yield " ".join(words[index : index + chunk_size])

    async def _generate(self, prompt: str) -> str:
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent",
                    params={"key": self.api_key},
                    json={"contents": [{"parts": [{"text": prompt}]}]},
                )
                response.raise_for_status()
                payload = response.json()
                candidates = payload.get("candidates", [])
                if not candidates:
                    return ""
                parts = candidates[0].get("content", {}).get("parts", [])
                return " ".join(part.get("text", "") for part in parts).strip()
        except Exception:
            return ""
