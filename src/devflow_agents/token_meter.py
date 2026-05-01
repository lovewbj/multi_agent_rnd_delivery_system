from __future__ import annotations

from dataclasses import dataclass

from .models import TokenUsage


@dataclass
class TokenMeter:
    """Token counter with a tiktoken fast path and a chars/4 fallback."""

    model: str = "gpt-4.1"

    def count(self, text: str) -> int:
        if not text:
            return 0
        try:
            import tiktoken

            try:
                encoding = tiktoken.encoding_for_model(self.model)
            except KeyError:
                encoding = tiktoken.get_encoding("cl100k_base")
            return len(encoding.encode(text))
        except Exception:
            return max(1, len(text) // 4)

    def usage(self, prompt: str, completion: str) -> TokenUsage:
        prompt_tokens = self.count(prompt)
        completion_tokens = self.count(completion)
        return TokenUsage(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
        )
