"""
Optional repair loop using local brain + vector memory.
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path
from typing import Tuple

from agent.brain import get_brain
from agent.memory import memory

MAX_RETRIES = 3


class SelfHealer:
    def attempt_fix(self, error: str, file_path: Path, code: str | None = None) -> Tuple[bool, str]:
        brain = get_brain()
        if not brain.is_ready():
            return False, code or ""

        original = code if code is not None else file_path.read_text(encoding="utf-8")
        past = memory.recall_similar_fixes(error)
        past_context = "\n\n".join(past) if past else ""
        err = error

        for attempt in range(1, MAX_RETRIES + 1):
            print(f"[HEALER] attempt {attempt}/{MAX_RETRIES}", flush=True)
            prompt = f"""Fix this Python error (Scrapy project).

ERROR:
{err}

FILE: {file_path.name}
CODE:
{original[:8000]}"""
            if past_context:
                prompt += f"\n\nPAST FIXES:\n{past_context}"

            fixed = brain.ask_for_code(task=prompt, error=err)
            fixed = self._extract_code(fixed)
            ok, syn_err = self._test_syntax(fixed)
            if ok:
                memory.remember_fix(error=error, broken_code=original, fixed_code=fixed, context=file_path.name)
                return True, fixed
            err = syn_err
            print(f"[HEALER] syntax still bad: {syn_err[:120]}", flush=True)

        return False, original

    def _extract_code(self, raw: str) -> str:
        m = re.search(r"```(?:python)?\s*\n(.*?)```", raw, re.DOTALL)
        return m.group(1).strip() if m else raw.strip()

    def _test_syntax(self, code: str) -> Tuple[bool, str]:
        try:
            compile(code, "<fix>", "exec")
            return True, ""
        except SyntaxError as e:
            return False, f"SyntaxError: {e}"

    def apply_fix(self, file_path: Path, fixed_code: str) -> None:
        backup = file_path.with_suffix(file_path.suffix + ".bak")
        shutil.copy2(file_path, backup)
        file_path.write_text(fixed_code, encoding="utf-8")
        print(f"[HEALER] backup: {backup.name}", flush=True)


healer = SelfHealer()
