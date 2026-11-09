"""Stage 8: thin OpenRouter client with a response cache, token/cost logging and a hard spend ceiling.

Every request is cached on disk by a hash of (model, messages, tools, settings), so a repeated call costs nothing and
is reproducible. Every real call appends its token usage and computed cost to logs/llm_usage.jsonl. Before a real call
the client refuses if the worst-case cost of that call would take cumulative spend past the ceiling in config/llm.yaml.
The API key is read from .env (OPENROUTER_API_KEY) and is never logged or written anywhere.
"""
import hashlib
import json
import os
import time
from pathlib import Path

import requests
import yaml

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config" / "llm.yaml"
CACHE_DIR = ROOT / "data" / "llm_cache"
USAGE_LOG = ROOT / "logs" / "llm_usage.jsonl"
ENV_PATH = ROOT / ".env"


class BudgetExceeded(RuntimeError):
    pass


class MissingKey(RuntimeError):
    pass


def load_config(path: Path = CONFIG_PATH) -> dict:
    with open(path) as f:
        return yaml.safe_load(f)


def read_key(env_path: Path | None = None) -> str | None:
    """OPENROUTER_API_KEY from the environment or the gitignored .env; never printed."""
    env_path = env_path or ENV_PATH          # looked up at call time so tests can point it elsewhere
    if os.environ.get("OPENROUTER_API_KEY"):
        return os.environ["OPENROUTER_API_KEY"]
    if env_path.exists():
        for line in env_path.read_text().splitlines():
            if line.strip().startswith("OPENROUTER_API_KEY="):
                return line.split("=", 1)[1].strip().strip("'\"") or None
    return None


def key_available(env_path: Path | None = None) -> bool:
    return read_key(env_path) is not None


def http_transport(payload: dict, cfg: dict) -> dict:
    key = read_key()
    if not key:
        raise MissingKey("OPENROUTER_API_KEY not found in the environment or .env")
    r = requests.post(cfg["base_url"], json=payload, timeout=cfg["timeout_seconds"],
                      headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    r.raise_for_status()
    return r.json()


class LLMClient:
    def __init__(self, cfg: dict | None = None, transport=http_transport, cache_dir: Path = CACHE_DIR,
                 usage_log: Path = USAGE_LOG):
        self.cfg, self.transport, self.cache_dir, self.usage_log = cfg or load_config(), transport, cache_dir, usage_log

    def spent(self) -> float:
        if not self.usage_log.exists():
            return 0.0
        return sum(json.loads(l).get("cost_usd", 0.0) for l in self.usage_log.read_text().splitlines() if l.strip())

    def _cost(self, prompt_tokens: int, completion_tokens: int) -> float:
        p = self.cfg["price_per_million_tokens"]
        return (prompt_tokens * p["input"] + completion_tokens * p["output"]) / 1e6

    def chat(self, messages: list[dict], tools: list[dict] | None = None) -> dict:
        """Return the raw response dict, plus `_cached` (bool). Raises BudgetExceeded rather than overspend."""
        payload = {"model": self.cfg["model"], "messages": messages, "temperature": self.cfg["temperature"],
                   "max_tokens": self.cfg["max_output_tokens"]}
        if tools:
            payload["tools"] = tools
        # cache_salt (evaluation only) lets repeated runs of an identical request be cached separately; it is not sent
        key = hashlib.sha256(json.dumps({**payload, "_salt": self.cfg.get("cache_salt", "")}, sort_keys=True).encode()).hexdigest()
        path = self.cache_dir / f"{key}.json"
        if path.exists():
            self._log({"key": key, "model": self.cfg["model"], "cached": True, "prompt_tokens": 0,
                       "completion_tokens": 0, "cost_usd": 0.0})
            return {**json.loads(path.read_text()), "_cached": True}
        worst = self._cost(len(json.dumps(payload)) // 3 + 1, self.cfg["max_output_tokens"])   # crude: ~3 chars/token
        if self.spent() + worst > self.cfg["budget"]["hard_ceiling_usd"]:
            raise BudgetExceeded(f"spent ${self.spent():.4f}; this call could cost ${worst:.4f}; "
                                 f"ceiling ${self.cfg['budget']['hard_ceiling_usd']:.2f}")
        resp = self.transport(payload, self.cfg)
        usage = resp.get("usage", {})
        pt, ct = usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0)
        self._log({"key": key, "model": self.cfg["model"], "cached": False, "prompt_tokens": pt,
                   "completion_tokens": ct, "cost_usd": self._cost(pt, ct)})
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(resp, indent=1))
        return {**resp, "_cached": False}

    def _log(self, row: dict) -> None:
        self.usage_log.parent.mkdir(parents=True, exist_ok=True)
        with open(self.usage_log, "a") as f:
            f.write(json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), **row}) + "\n")
