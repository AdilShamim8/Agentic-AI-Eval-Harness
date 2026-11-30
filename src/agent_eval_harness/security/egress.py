"""Judge egress allowlist — pin which hosts judge traffic may leave for.

The live judge posts case tasks, gold references, and agent answers to
``OPENAI_BASE_URL``. A misconfigured or attacker-controlled ``base_url``
(exfiltration route T3, see docs/security/THREAT-MODEL.md) would receive the
full evaluation corpus. This module makes the set of permitted judge hosts an
EXPLICIT operator decision instead of an ambient environment variable:

- ``AEH_JUDGE_ALLOWED_HOSTS``: comma-separated allowlist (host or
  ``host:port``). Default: ``api.openai.com`` — the documented default
  endpoint. Set it to your own gateway host when you run one.
- ``is_allowed_judge_host(base_url)`` parses the URL host and checks
  membership. Empty/unset entries are ignored; whitespace is trimmed.
- The check is exact-match on host (and port when the URL carries one) — no
  suffix matching, so ``evil-api.openai.com.attacker.tld`` and
  ``api.openai.com.evil.tld`` are both rejected.

A disallowed host is NOT an error: the live judge degrades to the
deterministic rubric backend with the reason recorded in the result metadata
(the same recorded-fallback policy as every other live failure). Egress
control fails closed without failing the evaluation.
"""

from __future__ import annotations

import os
from urllib.parse import urlsplit

DEFAULT_ALLOWED_JUDGE_HOSTS = "api.openai.com"


def allowed_judge_hosts(env: dict[str, str] | None = None) -> list[str]:
    """Parse the judge-host allowlist from the environment (or a given env)."""
    source = os.environ if env is None else env
    raw = source.get("AEH_JUDGE_ALLOWED_HOSTS", DEFAULT_ALLOWED_JUDGE_HOSTS)
    hosts = [h.strip().lower() for h in raw.split(",")]
    return [h for h in hosts if h]


def judge_host(base_url: str) -> str:
    """Extract the comparison key for a judge base URL: 'host' or 'host:port'."""
    url = base_url if "://" in base_url else f"https://{base_url}"
    parts = urlsplit(url)
    host = (parts.hostname or "").lower()
    if not host:
        return ""
    port = parts.port
    return f"{host}:{port}" if port else host


def is_allowed_judge_host(base_url: str, env: dict[str, str] | None = None) -> bool:
    """True when base_url's host ([:port]) is on the operator allowlist."""
    host = judge_host(base_url)
    if not host:
        return False
    return host in allowed_judge_hosts(env)
