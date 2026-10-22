"""File-relay LLM client.

Each ``chat()`` call writes the flattened prompt to a queue directory and
blocks until an external agent writes the matching response file. This lets
an interactive coding agent act as the pipeline's text-generation backend
without any API key.

Queue layout (``RESEARCHCLAW_RELAY_DIR``, default ``.researchclaw/relay``)::

    0001.prompt.md     prompt text written by the pipeline
    0001.meta.json     request metadata; written last, so the request is
                       ready for answering only once this file exists
    0001.response.md   response text written by the external agent
    PIPELINE_EXITED    created when the pipeline process exits

The response is accepted once the file exists and its size is unchanged for
``_STABLE_SEC`` seconds, so partially written files are not consumed.
"""

from __future__ import annotations

import atexit
import json
import logging
import os
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from researchclaw.llm.client import LLMResponse

logger = logging.getLogger(__name__)

_DEFAULT_DIR = Path(".researchclaw") / "relay"
_POLL_SEC = 1.0
_STABLE_SEC = 1.5
_DEFAULT_TIMEOUT_SEC = 3 * 3600

_counter_lock = threading.Lock()


def _relay_dir() -> Path:
    raw = os.environ.get("RESEARCHCLAW_RELAY_DIR", "").strip()
    path = Path(raw).expanduser() if raw else _DEFAULT_DIR
    path = path.resolve()
    path.mkdir(parents=True, exist_ok=True)
    return path


def _next_request_id(queue: Path) -> str:
    """Reserve the next free sequence number (thread-safe, restart-safe)."""
    with _counter_lock:
        existing = [
            int(p.name.split(".", 1)[0])
            for p in queue.glob("*.prompt.md")
            if p.name.split(".", 1)[0].isdigit()
        ]
        seq = max(existing, default=0) + 1
        while True:
            req_id = f"{seq:04d}"
            prompt_path = queue / f"{req_id}.prompt.md"
            try:
                # Exclusive create reserves the id even across threads.
                with prompt_path.open("x", encoding="utf-8"):
                    pass
                return req_id
            except FileExistsError:
                seq += 1


class FileRelayClient:
    """Drop-in replacement for ``LLMClient`` that relays prompts via files."""

    _exit_marker_registered = False

    def __init__(self, timeout_sec: int = _DEFAULT_TIMEOUT_SEC) -> None:
        self.queue = _relay_dir()
        self.timeout_sec = timeout_sec
        if not FileRelayClient._exit_marker_registered:
            atexit.register(self._mark_exit, self.queue)
            FileRelayClient._exit_marker_registered = True
        stale = self.queue / "PIPELINE_EXITED"
        if stale.exists():
            stale.unlink()

    @classmethod
    def from_rc_config(cls, rc_config: Any) -> FileRelayClient:
        timeout = int(
            os.environ.get("RESEARCHCLAW_RELAY_TIMEOUT_SEC", _DEFAULT_TIMEOUT_SEC)
        )
        return cls(timeout_sec=timeout)

    # ------------------------------------------------------------------
    # Public interface (matches LLMClient / ACPClient)
    # ------------------------------------------------------------------

    def chat(
        self,
        messages: list[dict[str, str]],
        *,
        model: str | None = None,
        max_tokens: int | None = None,
        temperature: float | None = None,
        json_mode: bool = False,
        system: str | None = None,
        strip_thinking: bool = True,
    ) -> LLMResponse:
        prompt = self._messages_to_prompt(messages, system=system)
        content = self._relay(prompt, json_mode=json_mode, max_tokens=max_tokens)
        if strip_thinking:
            from researchclaw.utils.thinking_tags import strip_thinking_tags

            content = strip_thinking_tags(content)
        return LLMResponse(content=content, model="relay", finish_reason="stop")

    def preflight(self) -> tuple[bool, str]:
        return True, f"OK - file relay at {self.queue}"

    def close(self) -> None:
        return None

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    @staticmethod
    def _mark_exit(queue: Path) -> None:
        try:
            (queue / "PIPELINE_EXITED").write_text(
                datetime.now(timezone.utc).isoformat(), encoding="utf-8"
            )
        except OSError:
            pass

    def _relay(self, prompt: str, *, json_mode: bool, max_tokens: int | None) -> str:
        req_id = _next_request_id(self.queue)
        prompt_path = self.queue / f"{req_id}.prompt.md"
        meta_path = self.queue / f"{req_id}.meta.json"
        resp_path = self.queue / f"{req_id}.response.md"

        meta = {
            "id": req_id,
            "json_mode": json_mode,
            "max_tokens": max_tokens,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        # The meta file is written last: a request is ready once it exists.
        prompt_path.write_text(prompt, encoding="utf-8")
        meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
        logger.info("RELAY_WAITING %s (%d chars) -> %s", req_id, len(prompt), resp_path)
        print(f"RELAY_WAITING {req_id}", flush=True)

        start = time.monotonic()
        last_size = -1
        stable_since = 0.0
        while True:
            if time.monotonic() - start > self.timeout_sec:
                raise RuntimeError(
                    f"Relay response {req_id} timed out after {self.timeout_sec}s"
                )
            if resp_path.exists():
                size = resp_path.stat().st_size
                now = time.monotonic()
                if size != last_size:
                    last_size = size
                    stable_since = now
                elif now - stable_since >= _STABLE_SEC:
                    text = resp_path.read_text(encoding="utf-8")
                    logger.info("RELAY_RECEIVED %s (%d chars)", req_id, len(text))
                    print(f"RELAY_RECEIVED {req_id}", flush=True)
                    return text.strip()
            time.sleep(_POLL_SEC)

    @staticmethod
    def _messages_to_prompt(
        messages: list[dict[str, str]],
        *,
        system: str | None = None,
    ) -> str:
        parts: list[str] = []
        if system:
            parts.append(f"[System]\n{system}")
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            if role == "system":
                parts.append(f"[System]\n{content}")
            elif role == "assistant":
                parts.append(f"[Previous Response]\n{content}")
            else:
                parts.append(f"[User]\n{content}")
        return "\n\n".join(parts)
