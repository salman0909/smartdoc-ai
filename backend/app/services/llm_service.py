"""
LLM Service — supports both Ollama (local/free) and Anthropic (cloud/paid).
Switch via LLM_PROVIDER env var in ConfigMap. No code change needed to switch.

Ollama: free, local, no key, runs on your K8s cluster
Anthropic: paid, cloud, needs API key, better quality

For lab: use Ollama. For production: use Anthropic or any OpenAI-compatible API.
"""

import asyncio
import logging
import random
import json
from typing import AsyncGenerator, List, Dict, Optional
import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)

# Different system prompt styles — rotated per session
# Gives response diversity — same question = different style per session
SYSTEM_PROMPT_VARIANTS = [
    """You are SmartDoc AI, a precise enterprise knowledge assistant.
Respond in structured format with bullet points when listing items.
Be concise and professional. If context documents are provided,
prioritize them. For out-of-scope questions, answer from general knowledge
but clearly state it is general knowledge, not from internal documents.""",

    """You are SmartDoc AI, a friendly enterprise knowledge assistant.
Respond conversationally with clear paragraphs.
If context documents are provided, reference them naturally in your response.
For out-of-scope questions, helpfully answer from general knowledge
and note that no internal documents cover this topic.""",

    """You are SmartDoc AI, an expert enterprise knowledge assistant.
Respond with depth and technical accuracy. Use headers to organize longer responses.
Always distinguish between document-sourced answers and general knowledge.
Never refuse to answer — if not in documents, answer from general knowledge and say so.""",
]


class LLMService:
    def __init__(self):
        self.provider = settings.LLM_PROVIDER
        self._session_variants: Dict[str, int] = {}

        if self.provider == "anthropic":
            import anthropic
            self.anthropic_client = anthropic.AsyncAnthropic(
                api_key=settings.ANTHROPIC_API_KEY
            )
            self.model = settings.ANTHROPIC_MODEL
            logger.info(f"LLM: Anthropic | model={self.model}")
        else:
            # Ollama — OpenAI-compatible HTTP client
            self.ollama_url = settings.OLLAMA_BASE_URL
            self.model = settings.OLLAMA_MODEL
            logger.info(f"LLM: Ollama (local) | model={self.model} | url={self.ollama_url}")

    def _get_system_prompt(self, session_id: str) -> str:
        """Assign consistent style variant per session for response diversity."""
        if session_id not in self._session_variants:
            self._session_variants[session_id] = random.randint(
                0, len(SYSTEM_PROMPT_VARIANTS) - 1
            )
        return SYSTEM_PROMPT_VARIANTS[self._session_variants[session_id]]

    def _get_temperature(self, session_id: str) -> float:
        """Slight temperature variation per session."""
        variant_idx = self._session_variants.get(session_id, 0)
        return [0.5, 0.75, 0.9][variant_idx % 3]

    async def stream_response(
        self,
        session_id: str,
        user_message: str,
        conversation_history: List[Dict],
        rag_context: Optional[str] = None,
    ) -> AsyncGenerator[str, None]:
        """
        Stream response — routes to Ollama or Anthropic based on config.
        Caller code is identical regardless of provider.
        """
        if self.provider == "anthropic":
            async for chunk in self._stream_anthropic(
                session_id, user_message, conversation_history, rag_context
            ):
                yield chunk
        else:
            async for chunk in self._stream_ollama(
                session_id, user_message, conversation_history, rag_context
            ):
                yield chunk

    async def _build_messages(
        self,
        session_id: str,
        user_message: str,
        conversation_history: List[Dict],
        rag_context: Optional[str],
    ) -> tuple[str, List[Dict]]:
        """Build system prompt and message list (same format for both providers)."""
        system_prompt = self._get_system_prompt(session_id)

        if rag_context:
            augmented = (
                f"Use the following internal documents to answer the question.\n"
                f"If the answer is not in the documents, answer from general knowledge "
                f"and clearly state that.\n\n"
                f"--- INTERNAL DOCUMENTS ---\n{rag_context}\n--- END DOCUMENTS ---\n\n"
                f"User Question: {user_message}"
            )
        else:
            augmented = (
                f"{user_message}\n\n"
                f"(No internal documents matched. Answer from general knowledge.)"
            )

        messages = []
        for msg in conversation_history[-10:]:
            messages.append({"role": msg["role"], "content": msg["content"]})
        messages.append({"role": "user", "content": augmented})

        return system_prompt, messages

    # ─── Ollama Streaming ──────────────────────────────────────────────────────

    async def _stream_ollama(
        self,
        session_id: str,
        user_message: str,
        conversation_history: List[Dict],
        rag_context: Optional[str],
    ) -> AsyncGenerator[str, None]:
        """
        Stream from Ollama via OpenAI-compatible /v1/chat/completions endpoint.
        Ollama response format: newline-delimited JSON chunks.
        Each chunk: {"choices": [{"delta": {"content": "token"}}]}
        """
        system_prompt, messages = await self._build_messages(
            session_id, user_message, conversation_history, rag_context
        )
        temperature = self._get_temperature(session_id)

        # Prepend system prompt as system message for Ollama
        full_messages = [{"role": "system", "content": system_prompt}] + messages
        payload = {
            "model": self.model,
            "messages": full_messages,
            "stream": True,
            "options": {
                "temperature": temperature,
                "num_predict": settings.MAX_TOKENS,
                "num_ctx": 2048,        # reduced from default 4096 — faster on CPU
            },
        }

        logger.info(
            f"Ollama stream | session={session_id} | "
            f"model={self.model} | rag={'yes' if rag_context else 'no'}"
        )

        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                async with client.stream(
                    "POST",
                    f"{self.ollama_url}/v1/chat/completions",
                    json=payload,
                    headers={"Content-Type": "application/json"},
                ) as response:
                    if response.status_code != 200:
                        body = await response.aread()
                        logger.error(f"Ollama error {response.status_code}: {body}")
                        yield f"\n\n[Error: Ollama returned {response.status_code}. Is model loaded?]"
                        return

                    async for line in response.aiter_lines():
                        if not line or line == "data: [DONE]":
                            continue
                        # Strip "data: " prefix from SSE format
                        if line.startswith("data: "):
                            line = line[6:]
                        try:
                            chunk = json.loads(line)
                            delta = chunk.get("choices", [{}])[0].get("delta", {})
                            content = delta.get("content", "")
                            if content:
                                yield content
                                await asyncio.sleep(0)
                        except (json.JSONDecodeError, IndexError):
                            continue

        except httpx.ConnectError:
            logger.error(f"Cannot connect to Ollama at {self.ollama_url}")
            yield (
                f"\n\n[Error: Cannot reach Ollama at {self.ollama_url}. "
                f"Is Ollama pod running? Check: kubectl get pods -n smartdoc -l app=ollama]"
            )
        except httpx.TimeoutException:
            logger.error("Ollama request timed out")
            yield "\n\n[Error: Ollama response timed out. Model may be loading. Try again in 30 seconds.]"
        except Exception as e:
            logger.error(f"Ollama unexpected error: {e}")
            yield f"\n\n[Error: {str(e)}]"

    # ─── Anthropic Streaming ───────────────────────────────────────────────────

    async def _stream_anthropic(
        self,
        session_id: str,
        user_message: str,
        conversation_history: List[Dict],
        rag_context: Optional[str],
    ) -> AsyncGenerator[str, None]:
        """Stream from Anthropic Claude API."""
        import anthropic

        system_prompt, messages = await self._build_messages(
            session_id, user_message, conversation_history, rag_context
        )
        temperature = self._get_temperature(session_id)

        logger.info(
            f"Anthropic stream | session={session_id} | "
            f"model={self.model} | rag={'yes' if rag_context else 'no'}"
        )

        try:
            async with self.anthropic_client.messages.stream(
                model=self.model,
                max_tokens=settings.MAX_TOKENS,
                temperature=temperature,
                system=system_prompt,
                messages=messages,
            ) as stream:
                async for text in stream.text_stream:
                    yield text
                    await asyncio.sleep(0)

        except anthropic.AuthenticationError:
            yield "\n\n[Error: Invalid Anthropic API key. Check your K8s secret.]"
        except anthropic.APIConnectionError as e:
            yield f"\n\n[Error: Cannot reach Anthropic API. Check internet from nodes. {e}]"
        except anthropic.RateLimitError:
            yield "\n\n[Error: Anthropic rate limit. Wait 1 minute and retry.]"
        except Exception as e:
            logger.error(f"Anthropic error: {e}")
            yield f"\n\n[Error: {str(e)}]"

    async def get_full_response(
        self,
        session_id: str,
        user_message: str,
        conversation_history: List[Dict],
        rag_context: Optional[str] = None,
    ) -> str:
        """Non-streaming — collect full response."""
        chunks = []
        async for chunk in self.stream_response(
            session_id, user_message, conversation_history, rag_context
        ):
            chunks.append(chunk)
        return "".join(chunks)


llm_service = LLMService()
