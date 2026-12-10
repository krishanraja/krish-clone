"""Krish's voice rules, read live from ai-harness krish-voice, and the speech receipt.

His voice lives in one place, ai-harness `skills/krish-voice` (Ruling, Krish, 2026-12-10: his voice lives in ai-harness
krish-voice; every place that writes or speaks in his name points there at the right moment, krish-clone and ghostwriter
above all). This module keeps no rule of its own. `live/krish-voice.json` is the pointer; each run resolves ai-harness
main to one commit, reads the kill list at that commit and records the commit beside what it made. A failed read raises
VoiceUnavailable and the run stops: never act from memory or an older copy.

Two moments use it:

- `clone script` checks the voice session's reading script against the kill list and reports every hit.
- `clone speech check` lets a registered synthetic voice speak only text whose check_voice pass is bound to it by
  sha256. Control Center's check_voice answers without echoing the channel or the text, so the session that ran it
  writes a receipt: {"channel": "<where it lands>", "chunks": [{"sha256": "<chunk sha256>", "result": <its answer>}]},
  the chunks cut the way `speech_chunks` cuts (the same cut as ghostwriter's `gw voice chunks`).
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POINTER = ROOT / "live" / "krish-voice.json"
KILL_LIST = "skills/krish-voice/references/kill-list.json"
REPO = "krishanraja/ai-harness"
LOCAL_ENV = "KRISH_CLONE_AI_HARNESS"
CHUNK_MAX = 20_000


class VoiceUnavailable(Exception):
    """krish-voice could not be read at a pinned commit; the run stops."""


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def pointer(path: Path = POINTER) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as failed:
        raise VoiceUnavailable(f"the pointer {path.name} is not readable: {failed}") from None
    if data.get("owner_repo") != REPO or not any(t.get("path") == KILL_LIST for t in data.get("targets", [])):
        raise VoiceUnavailable(f"the pointer {path.name} does not name {REPO} {KILL_LIST}")
    return data


def _http(url: str, accept: str) -> str:
    request = urllib.request.Request(url, headers={"Accept": accept, "User-Agent": "krish-clone"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8")


def read_at_main(rel: str, local: str | None = None) -> tuple[str, str]:
    """(commit, text) of one ai-harness file at main, resolved once. A local checkout wins when KRISH_CLONE_AI_HARNESS names one."""
    pointer()
    local = local if local is not None else os.environ.get(LOCAL_ENV)
    try:
        if local:
            subprocess.run(["git", "-C", local, "fetch", "--quiet", "origin", "main"], check=False, capture_output=True, timeout=120)
            rev = subprocess.run(["git", "-C", local, "rev-parse", "origin/main"], check=True, capture_output=True, text=True).stdout.strip()
            text = subprocess.run(["git", "-C", local, "show", f"{rev}:{rel}"], check=True, capture_output=True).stdout.decode("utf-8")
            return rev, text
        rev = _http(f"https://api.github.com/repos/{REPO}/commits/main", "application/vnd.github.sha").strip()
        if not re.fullmatch(r"[0-9a-f]{40}", rev):
            raise VoiceUnavailable("ai-harness main did not resolve to a commit")
        return rev, _http(f"https://raw.githubusercontent.com/{REPO}/{rev}/{rel}", "text/plain")
    except VoiceUnavailable:
        raise
    except Exception as failed:  # any failed read stops the run
        raise VoiceUnavailable(f"ai-harness {rel} is not readable at main: {failed}") from None


def load_kill_list(local: str | None = None) -> tuple[str, str, dict]:
    """(commit, sha256 of the file, the kill list) read live at one pinned commit."""
    rev, text = read_at_main(KILL_LIST, local)
    try:
        data = json.loads(text)
    except ValueError as failed:
        raise VoiceUnavailable(f"the kill list is not JSON: {failed}") from None
    if not isinstance(data.get("hard"), dict):
        raise VoiceUnavailable("the kill list has no hard rules")
    return rev, sha256_text(text), data


@dataclass
class Hit:
    rule: str
    line: int
    match: str
    message: str


@dataclass
class ScriptCheck:
    hits: list[Hit] = field(default_factory=list)
    applied: list[str] = field(default_factory=list)
    not_applied: list[str] = field(default_factory=list)


def _js_to_py(pattern: str) -> str:
    """The kill list writes some patterns for JavaScript's u flag; \\u{...} becomes Python's \\U form."""
    return re.sub(r"\\u\{([0-9A-Fa-f]{1,6})\}", lambda m: "\\U" + m.group(1).rjust(8, "0"), pattern)


def _line(text: str, index: int) -> int:
    return text.count("\n", 0, index) + 1


def check_script(text: str, kill_list: dict) -> ScriptCheck:
    """Every hard kill-list hit in spoken words. Rules this reader cannot apply are named, never skipped silently;
    check_voice applies them all when the words are checked for a channel."""
    out = ScriptCheck()
    for rule, spec in kill_list["hard"].items():
        if not isinstance(spec, dict):
            out.not_applied.append(rule)
            continue
        message = str(spec.get("message") or rule)
        found: list[tuple[int, str]] = []
        if isinstance(spec.get("chars"), list):
            for ch in spec["chars"]:
                found += [(m.start(), m.group(0)) for m in re.finditer(re.escape(ch), text)]
        elif isinstance(spec.get("list"), list):
            for word in spec["list"]:
                w = re.escape(str(word)).replace(r"\ ", r"\s+")
                found += [(m.start(), m.group(0)) for m in re.finditer(rf"(?<![\w']){w}(?![\w'])", text, re.I)]
        elif isinstance(spec.get("map"), dict):
            for us, uk in spec["map"].items():
                found += [(m.start(), f"{m.group(0)} (British: {uk})") for m in re.finditer(rf"\b{re.escape(us)}\b", text, re.I)]
        elif isinstance(spec.get("patterns"), list):
            compiled = []
            for i, p in enumerate(spec["patterns"]):
                try:
                    compiled.append(re.compile(_js_to_py(p)))
                except re.error:
                    out.not_applied.append(f"{rule} pattern {i + 1}")
            if not compiled:
                out.not_applied.append(rule)
                continue
            for c in compiled:
                found += [(m.start(), m.group(0)) for m in c.finditer(text)]
        elif isinstance(spec.get("range"), list) and len(spec["range"]) == 2:
            try:
                c = re.compile("[" + _js_to_py(spec["range"][0]) + "-" + _js_to_py(spec["range"][1]) + "]")
            except re.error:
                out.not_applied.append(rule)
                continue
            found += [(m.start(), m.group(0)) for m in c.finditer(text)]
        else:
            out.not_applied.append(rule)
            continue
        out.applied.append(rule)
        for i, match in sorted(found):
            said = match.split(" (British: ")[0].strip()
            fix = match.split(" (British: ")[1].rstrip(")") if " (British: " in match else ""
            out.hits.append(Hit(rule, _line(text, i), match.strip(), message.replace("{match}", said).replace("{fix}", fix)))
    return out


def speech_chunks(text: str, limit: int = CHUNK_MAX) -> list[str]:
    """The text cut at paragraph breaks into chunks of at most `limit` characters (ghostwriter src/voice.ts cuts the same way)."""
    parts: list[str] = []
    cur = ""
    for para in re.split(r"(\n\s*\n)", text):
        if len(cur) + len(para) <= limit:
            cur += para
            continue
        if cur.strip():
            parts.append(cur)
        cur = ""
        rest = para
        while len(rest) > limit:
            parts.append(rest[:limit])
            rest = rest[limit:]
        cur = rest
    if cur.strip():
        parts.append(cur)
    return parts


def speech_problems(text: str, receipt) -> tuple[str, list[str]]:
    """('pass' | 'unchecked' | 'failed', reasons). Only 'pass' lets a registered synthetic voice say the text."""
    if not isinstance(receipt, dict):
        return "unchecked", ["no check_voice receipt: a synthetic voice of Krish speaks only checked text"]
    reasons: list[str] = []
    if not isinstance(receipt.get("channel"), str) or not receipt["channel"]:
        reasons.append("the receipt names no channel")
    want = [sha256_text(c) for c in speech_chunks(text)]
    got = receipt.get("chunks") if isinstance(receipt.get("chunks"), list) else []
    if len(got) != len(want):
        reasons.append(f"check_voice covered {len(got)} chunk(s); the text has {len(want)}")
    hard: list[str] = []
    for i, (w, g) in enumerate(zip(want, got), start=1):
        if not isinstance(g, dict) or g.get("sha256") != w:
            reasons.append(f"chunk {i}: check_voice ran on other words")
            continue
        result = g.get("result") if isinstance(g.get("result"), dict) else {}
        if result.get("ok") is not True:
            reasons.append(f"chunk {i}: check_voice did not answer ok")
            continue
        rules = sorted({str(h.get("rule", "rule")) for h in result.get("hard") or [] if isinstance(h, dict)})
        if result.get("pass") is False or rules:
            hard.append(f"chunk {i}: check_voice hard fail{': ' + ', '.join(rules) if rules else ''}")
    if reasons:
        return "unchecked", reasons
    if hard:
        return "failed", hard
    return "pass", []
