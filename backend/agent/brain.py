"""
Local GGUF inference via llama-cpp-python (no Ollama, no HTTP API).
Model loads on first use (lazy) so `python core/app.py` stays fast for smoke tests.
"""

from __future__ import annotations

import json
import logging
import threading
import requests
from pathlib import Path
from typing import Any, Callable, Optional

try:
    import gpt4all
    GPT4ALL_AVAILABLE = True
except ImportError:
    GPT4ALL_AVAILABLE = False

logger = logging.getLogger("ScrapyGUI.Brain")

ROOT = Path(__file__).resolve().parent.parent.parent # Project Root
CONFIG_FILE = ROOT / "backend" / "config" / "model_config.json"


class AgentBrain:
    _instance: Optional["AgentBrain"] = None
    _singleton_lock = threading.Lock()

    def __new__(cls) -> "AgentBrain":
        if cls._instance is None:
            with cls._singleton_lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self) -> None:
        if getattr(self, "_initialized", False):
            return
        self._initialized = True
        self._model_lock = threading.Lock()
        self._llm: Any = None
        self._config = self._load_config()
        self._enabled = bool(self._config.get("enabled", True))
        self._load_attempted = False
        self._helper_mode = False
        self._error_msg = ""

    def _load_config(self) -> dict:
        if CONFIG_FILE.exists():
            with CONFIG_FILE.open(encoding="utf-8") as f:
                return json.load(f)
        return {"enabled": False, "reason": "No model_config.json"}

    def _ensure_loaded(self) -> None:
        # If already loaded successfully, stop
        if self._llm:
            return
            
        # Allow retry if it failed before
        with self._model_lock:
            self._load_attempted = True
            
        # Start loading in a background thread
        def bg_load():
            try:
                self._load_model()
            except Exception as e:
                logger.error(f"Background load error: {e}")
        
        threading.Thread(target=bg_load, daemon=True).start()

    def _load_model(self) -> None:
        logger.info("Starting _load_model...")
        self._config = self._load_config()
        if not GPT4ALL_AVAILABLE:
            logger.error("gpt4all library not available.")
            self._helper_mode = True
            return

        model_name = self._config.get("active_model", "Phi-3-mini-4k-instruct.Q4_0.gguf")
        model_path = ROOT / "backend" / "models" / model_name
        
        if not model_path.exists():
            logger.error(f"Model file missing at: {model_path}")
            self._error_msg = f"Model missing: {model_name}"
            self._helper_mode = True
            return

        try:
            logger.info(f"Invoking GPT4All constructor for: {model_path}")
            # Try to use the model file directly
            self._llm = gpt4all.GPT4All(
                model_name=str(model_path),
                allow_download=False
            )
            logger.info("GPT4All constructor completed. AI is READY.")
        except Exception as e:
            logger.error(f"GPT4All load failed: {e}")
            self._llm = None
            self._helper_mode = True

    def is_ready(self) -> bool:
        return bool(self._enabled)

    def _ensure_loaded(self) -> None:
        if self._llm or self._helper_mode:
            return
            
        with self._model_lock:
            if self._load_attempted:
                return
            self._load_attempted = True
            
        print("[AI BRAIN] Triggering background load...", flush=True)
        def bg_load():
            try:
                self._load_model()
            except Exception as e:
                print(f"[AI BRAIN] Load Exception: {e}", flush=True)
                self._helper_mode = True
        
        threading.Thread(target=bg_load, daemon=True).start()

    def ask(
        self,
        prompt: str,
        system: str | None = None,
        max_tokens: int = 1024,
        temperature: float = 0.1,
        stream_callback: Callable[[str], None] | None = None,
    ) -> str:
        self._ensure_loaded()
        
        # Wait up to 5 seconds for model if it's loading, otherwise return "starting up"
        import time
        for _ in range(10):
            if self._llm or self._helper_mode:
                break
            time.sleep(0.5)

        if self._helper_mode:
            import os
            api_key = os.environ.get("GOOGLE_API_KEY")
            if api_key:
                return self._ask_gemini(prompt, api_key)
            return "Local AI is in Helper Mode. How can I help with Scrapy?"

        if not self._llm:
            return "Local AI is still starting up... Please wait 30 seconds and try again."

        with self._model_lock:
            try:
                with self._llm.chat_session(system or "You are a Scrapy expert."):
                    response = self._llm.generate(prompt, max_tokens=max_tokens, temp=temperature)
                return response or "No response generated."
            except Exception as e:
                return f"Error: {e}"

    def stream_ask(
        self,
        prompt: str,
        system: str | None = None,
        max_tokens: int = 1024,
        temperature: float = 0.1,
    ):
        self._ensure_loaded()
        if not self.is_ready():
            yield "[AI agent not available]"
            return

        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        
        # Wait up to 5 seconds
        import time
        for _ in range(10):
            if self._llm or self._helper_mode:
                break
            time.sleep(0.5)

        if self._helper_mode:
            yield "Local AI is in Helper Mode. How can I help?"
            return

        if not self._llm:
            yield "Local AI is still starting up... Please wait a moment."
            return

        with self._model_lock:
            try:
                with self._llm.chat_session(system or "You are a Scrapy expert."):
                    response = self._llm.generate(
                        prompt,
                        max_tokens=max_tokens,
                        temp=temperature
                    )
                yield response or "No response generated."
            except Exception as e:
                yield f"Error: {e}"

    def ask_for_code(self, task: str, context_code: str = "", error: str = "") -> str:
        system = """You are an expert Python developer specialized in Scrapy.
Output only valid Python code when asked to fix or write code. No markdown fences."""
        prompt = task
        if context_code:
            prompt += f"\n\nExisting code:\n```python\n{context_code}\n```"
        if error:
            prompt += f"\n\nError:\n{error}"
        return self.ask(prompt, system=system, max_tokens=1024, temperature=0.05)

    def ask_for_analysis(self, question: str, context: str = "") -> str:
        system = "You are a Scrapy expert. Be concise and actionable."
        prompt = question
        if context:
            prompt += f"\n\nContext:\n{context}"
        return self.ask(prompt, system=system, max_tokens=512, temperature=0.3)

    def _ask_gemini(self, prompt: str, api_key: str) -> str:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={api_key}"
        headers = {"Content-Type": "application/json"}
        payload = {
            "contents": [{"parts": [{"text": prompt}]}]
        }
        try:
            r = requests.post(url, headers=headers, json=payload, timeout=10)
            r.raise_for_status()
            j = r.json()
            return j["candidates"][0]["content"]["parts"][0]["text"]
        except Exception as e:
            return f"Gemini Error: {e}"


def get_brain() -> AgentBrain:
    return AgentBrain()
