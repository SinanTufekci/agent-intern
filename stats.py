"""Local usage statistics: numbers about delegated calls, never their content.

One JSON line per delegated tool call goes to ``~/.agent-intern/stats.jsonl`` (mode 0600):
when, which tool and backend, how long, whether it worked and, if not, a *category*. No
prompt, answer, path or raw error text is ever stored; raw errors can carry paths and keys.

Recording is one FastMCP middleware (``stats_tools.StatsMiddleware``), so no backend needs
code of its own. The middleware puts a small mutable ``CallNote`` in ``CURRENT_NOTE`` before
the call runs. The shared spawn path (``proc_tree``) and a few bridges *note* what happened
into it (exit code, timeout, missing CLI, cancellation, token counts); the middleware reads
the note after the call. Contextvars follow ``asyncio.to_thread``, and the note is mutable,
so the thread's notes are visible to the middleware. A plain thread pool does not copy
the context; the swarm submits its workers in a copy (``swarm._submit_in_context``), so
their notes land here too, and it also reports its result counts through ``note_swarm``,
which then decide the swarm's outcome (see ``classify``).

This module is a leaf (standard library only) so ``proc_tree`` can import it. Nothing here
may raise into a tool call: every public ``note_*`` and ``record`` swallows its own errors.

``AGENT_INTERN_NO_STATS=1`` turns recording off (reading an existing file still works).
"""

from __future__ import annotations

import contextvars
import json
import math
import os
import re
import threading
import time
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Optional

RETENTION_DAYS = 90
MAX_BYTES = 5 * 1024 * 1024
SCHEMA = 1
DISABLE_ENV = "AGENT_INTERN_NO_STATS"

CATEGORIES = (
    "ok",
    "timeout",
    "quota",
    "auth",
    "not_installed",
    "cancelled",
    "nesting",
    "exit_error",
    "error",
    "refused",
    "partial",
    "other",
)

_BACKENDS = (
    "antigravity",
    "codex",
    "copilot",
    "cursor",
    "claude",
    "grok",
    "kimi",
    "opencode",
    "muse",
)
# Tools that are not delegated work: they never count, so health comes from real calls only.
_NOT_RECORDED_SUFFIXES = ("_status",)
_NOT_RECORDED = frozenset({"agent_stats", "swarm_presets"})


def enabled() -> bool:
    """False when the user turned recording off."""
    return os.environ.get(DISABLE_ENV, "").strip().lower() not in ("1", "true", "yes", "on")


def stats_path() -> Path:
    return Path.home() / ".agent-intern" / "stats.jsonl"


# ---------------------------------------------------------------- what happened in a call
class CallNote:
    """What the spawn path saw during one tool call. Thread-safe; fields only ever grow."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.spawns = 0
        self.last_rc: Optional[int] = None
        self.flags: set[str] = set()
        self.tokens: dict[str, int] = {}
        self.workers: Optional[int] = None
        self.workers_ok: Optional[int] = None
        self.run_id: Optional[str] = None


CURRENT_NOTE: contextvars.ContextVar[Optional[CallNote]] = contextvars.ContextVar(
    "agent_intern_stats_note", default=None
)


def note_exit(returncode: Optional[int]) -> None:
    """An agent process finished with `returncode` (call from the shared spawn path)."""
    try:
        n = CURRENT_NOTE.get()
        if n is not None and isinstance(returncode, int):
            with n._lock:
                n.spawns += 1
                n.last_rc = returncode
    except Exception:  # noqa: BLE001 - statistics must never touch a call
        pass


def note_flag(flag: str) -> None:
    """Something that ends a call early: timeout, not_installed, cancelled, nesting."""
    try:
        n = CURRENT_NOTE.get()
        if n is not None and flag in CATEGORIES:
            with n._lock:
                n.flags.add(flag)
    except Exception:  # noqa: BLE001
        pass


def note_tokens(
    input_tokens: Optional[int] = None,
    output_tokens: Optional[int] = None,
    cache_read_tokens: Optional[int] = None,
) -> None:
    """Token counts a backend reported for this call. Added up over its turns; ignores
    anything that is not a non-negative int."""
    try:
        n = CURRENT_NOTE.get()
        if n is None:
            return
        with n._lock:
            for key, value in (
                ("i", input_tokens),
                ("o", output_tokens),
                ("c", cache_read_tokens),
            ):
                if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
                    n.tokens[key] = n.tokens.get(key, 0) + value
    except Exception:  # noqa: BLE001
        pass


_RUN_ID_RE = re.compile(r"^\d{8}-\d{6}-[0-9a-f]{6}$")


def note_usage(usage: Any) -> None:
    """Token counts from a backend's own `usage` object (agy's JSON result has
    input_tokens, output_tokens and cache_read_tokens). Anything else is ignored."""
    if isinstance(usage, dict):
        note_tokens(
            usage.get("input_tokens"), usage.get("output_tokens"), usage.get("cache_read_tokens")
        )


def note_swarm(total: int, ok: int, run_dir: Optional[str] = None) -> None:
    """A swarm or preset finished: `ok` of `total` workers answered. `run_dir` is the folder
    the long answers went to, if any; only its name (the run id) is kept."""
    try:
        n = CURRENT_NOTE.get()
        if n is None:
            return
        with n._lock:
            n.workers = int(total)
            n.workers_ok = int(ok)
            if run_dir:
                name = os.path.basename(str(run_dir).rstrip("/\\"))
                if _RUN_ID_RE.match(name):
                    n.run_id = name
    except Exception:  # noqa: BLE001
        pass


def note_run_dir(run_dir: Any) -> None:
    """Where this call's long answers were saved (only the run id is kept)."""
    try:
        n = CURRENT_NOTE.get()
        if n is None or not run_dir:
            return
        name = os.path.basename(str(run_dir).rstrip("/\\"))
        if _RUN_ID_RE.match(name):
            with n._lock:
                n.run_id = name
    except Exception:  # noqa: BLE001
        pass


# --------------------------------------------------------------------------- classification
_QUOTA_RE = re.compile(
    r"quota|rate.?limit|usage limit|too many requests|resource.?exhausted|\b429\b|exhausted",
    re.IGNORECASE,
)
_AUTH_RE = re.compile(
    r"not (?:logged|signed) in|log ?in required|please (?:log|sign) ?in|unauthori[sz]ed|"
    r"authentication|invalid api key|\b401\b|\bnot authenticated\b",
    re.IGNORECASE,
)


def _text_category(text: str) -> Optional[str]:
    """Best effort only: quota and auth failures are worded by the CLIs, so this reads the
    start of the result text. It is used when the spawn path saw a non-zero exit, or saw
    nothing (a watched run), and never to turn a clean exit into a failure."""
    head = (text or "")[:2000]
    if _QUOTA_RE.search(head):
        return "quota"
    if _AUTH_RE.search(head):
        return "auth"
    return None


def classify(
    note: CallNote, text: str = "", exc: Optional[BaseException] = None
) -> tuple[bool, str, str]:
    """(ok, category, source) for one finished call. `source` is "spawn" when the exit status
    came from the process itself, "swarm" from worker counts, "text" when only the result
    text was available, and "exception" for a raised error.

    A swarm's workers run in a copy of the call's context (swarm._submit_in_context), so
    one worker's timeout lands on the swarm's note too. Only a cancellation ends a whole
    swarm; otherwise its worker counts decide, and a flag names the cause only when no
    worker answered."""
    if "cancelled" in note.flags:
        return False, "cancelled", "spawn"
    early = next((f for f in ("not_installed", "timeout", "nesting") if f in note.flags), None)
    if early and note.workers is None:
        return False, early, "spawn"
    if exc is not None:
        if type(exc).__name__ == "CliNotFound":
            return False, "not_installed", "exception"
        if isinstance(
            exc, ValueError
        ):  # a bad argument (e.g. a missing workspace): not the backend's fault
            return False, "refused", "exception"
        return False, "error", "exception"
    if note.workers is not None:
        total, good = note.workers, note.workers_ok or 0
        if total and good == total:
            return True, "ok", "swarm"
        if good == 0:
            return False, early or _text_category(text) or "error", "swarm"
        return True, "partial", "swarm"
    if note.spawns:
        if note.last_rc == 0:
            return True, "ok", "spawn"
        return False, _text_category(text) or "exit_error", "spawn"
    # nothing noted (a watched run, or a path without the hooks): read the text
    cat = _text_category(text)
    if cat:
        return False, cat, "text"
    if (text or "").lstrip().lower().startswith(("error", "[agent-intern] error")):
        return False, "other", "text"
    return True, "ok", "text"


# ----------------------------------------------------------------------- tool -> backend
def describe_tool(name: str) -> Optional[tuple[str, str]]:
    """(backend, kind) for a delegating tool, None for everything that is not recorded."""
    if name in _NOT_RECORDED or name.endswith(_NOT_RECORDED_SUFFIXES):
        return None
    if name == "agent_swarm":
        return "swarm", "swarm"
    if name == "preset_swarm":
        return "swarm", "preset"
    if name == "antigravity_image_swarm":
        return "antigravity", "image"
    for backend in _BACKENDS:
        if name.startswith(backend + "_"):
            kind = name[len(backend) + 1 :]
            if kind in ("ask", "continue", "image"):
                return backend, kind
    return None


# A model id: letters, digits and . _ : + - with at most one "provider/model" slash. Anything
# path-like (leading dot or slash, backslash, drive letter, "..", more than one slash) is dropped.
_MODEL_ID = re.compile(r"^[A-Za-z0-9][\w.:+-]{0,47}(?:/[A-Za-z0-9][\w.:+-]{0,47})?$")
_SANDBOXES = frozenset({"read-only", "workspace-write", "danger-full-access"})


def _model(value: Any) -> Optional[str]:
    if not isinstance(value, str) or ".." in value:
        return None
    return value if _MODEL_ID.match(value) else None


def _sandbox(value: Any) -> Optional[str]:
    return value if isinstance(value, str) and value in _SANDBOXES else None


def build_record(
    tool: str,
    arguments: Optional[dict],
    note: CallNote,
    elapsed_s: float,
    text: str = "",
    exc: Optional[BaseException] = None,
    now: Optional[float] = None,
) -> Optional[dict]:
    """The line to store for a finished call, or None if this tool is not recorded.
    `arguments` contributes only the model name, the sandbox word and the watch flag, each
    only if it looks like a short identifier; the prompt is never read."""
    described = describe_tool(tool)
    if described is None:
        return None
    backend, kind = described
    ok, cat, src = classify(note, text, exc)
    args = arguments if isinstance(arguments, dict) else {}
    rec: dict[str, Any] = {
        "v": SCHEMA,
        "ts": int(now if now is not None else time.time()),
        "tool": tool,
        "backend": backend,
        "kind": kind,
        "ok": ok,
        "cat": cat,
        "src": src,
        "ms": int(max(0.0, elapsed_s) * 1000),
    }
    model, sandbox = _model(args.get("model")), _sandbox(args.get("sandbox"))
    if model:
        rec["model"] = model
    if sandbox:
        rec["sandbox"] = sandbox
    if args.get("watch") is True:
        rec["watch"] = True
    if note.workers is not None:
        rec["workers"], rec["workers_ok"] = note.workers, note.workers_ok or 0
    if note.run_id:
        rec["run"] = note.run_id
    if note.tokens:
        rec["tok"] = dict(note.tokens)
    return rec


# ---------------------------------------------------------------------------- the file
_WRITE_LOCK = threading.Lock()
_PRUNED = False


def _line_ts(line: str) -> Optional[float]:
    """The `ts` of a stored line, or None for anything that is not a record object with a
    numeric timestamp (bad JSON, a bare list or string, a missing or odd `ts`)."""
    try:
        obj = json.loads(line)
    except ValueError:
        return None
    ts = obj.get("ts") if isinstance(obj, dict) else None
    ok = isinstance(ts, (int, float)) and not isinstance(ts, bool)
    return float(ts) if ok else None


def _prune_locked(path: Path, now: float) -> None:
    """Keep the last RETENTION_DAYS (and at most MAX_BYTES) of lines. Another server process
    appending during the rewrite can lose a line; that is accepted for a statistics file."""
    cutoff = now - RETENTION_DAYS * 86400
    try:
        size = path.stat().st_size
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            first = fh.readline()
        first_ts = _line_ts(first)
    except OSError:
        return
    if size == 0 or (size <= MAX_BYTES and first_ts is not None and first_ts >= cutoff):
        return
    keep: list[str] = []
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            ts = _line_ts(line)
            if ts is not None and ts >= cutoff:
                keep.append(line if line.endswith("\n") else line + "\n")
    total = 0
    trimmed: list[str] = []
    for line in reversed(keep):
        total += len(line.encode("utf-8"))
        if total > MAX_BYTES:
            break
        trimmed.append(line)
    trimmed.reverse()
    tmp = path.with_name(path.name + ".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.writelines(trimmed)
    os.replace(tmp, path)


def record(rec: Optional[dict], path: Optional[Path] = None, now: Optional[float] = None) -> bool:
    """Append one record. Returns whether it was written; never raises."""
    global _PRUNED
    if rec is None or not enabled():
        return False
    try:
        target = path or stats_path()
        line = json.dumps(rec, separators=(",", ":"), sort_keys=True) + "\n"
        with _WRITE_LOCK:
            target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            if not _PRUNED:
                _PRUNED = True
                _prune_locked(target, now if now is not None else time.time())
            fd = os.open(target, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
            try:
                os.write(fd, line.encode("utf-8"))
            finally:
                os.close(fd)
        return True
    except Exception:  # noqa: BLE001 - a full disk or a locked file must not touch a call
        return False


def read_records(
    days: int = 7,
    path: Optional[Path] = None,
    now: Optional[float] = None,
    since: Optional[float] = None,
) -> list[dict]:
    """Records from the last `days` days (or from `since` on), oldest first. A bad line is
    skipped."""
    cutoff = (
        since
        if since is not None
        else (now if now is not None else time.time()) - max(1, days) * 86400
    )
    out: list[dict] = []
    try:
        with open(path or stats_path(), "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                try:
                    rec = json.loads(line)
                except ValueError:
                    continue
                if (
                    isinstance(rec, dict)
                    and isinstance(rec.get("ts"), (int, float))
                    and rec["ts"] >= cutoff
                ):
                    out.append(rec)
    except OSError:
        pass
    return out


# ----------------------------------------------------------------------------- summary
# Days and weeks are the machine's local time: the server runs on the user's own machine,
# so a day ends at the user's midnight, not at UTC's.
def _day(ts: float) -> str:
    return datetime.fromtimestamp(ts).strftime("%Y-%m-%d")


def _week(ts: float) -> str:
    y, w, _ = datetime.fromtimestamp(ts).isocalendar()
    return f"{y}-W{w:02d}"


def _bucket_unit(days: int) -> str:
    """How the page's chart splits a range: hours for one day, days up to a month, weeks
    beyond, so no range draws more than about 31 bars."""
    return "hour" if days <= 1 else "day" if days <= 31 else "week"


def _bucket_start(ts: float, unit: str) -> datetime:
    t = datetime.fromtimestamp(ts)
    if unit == "hour":
        return t.replace(minute=0, second=0, microsecond=0)
    t = t.replace(hour=0, minute=0, second=0, microsecond=0)
    return t - timedelta(days=t.weekday()) if unit == "week" else t


def _bucket_starts(days: int, now: float) -> list[datetime]:
    """Every bucket of the range, oldest first, the current one last: 24 hours, `days`
    days, or enough ISO weeks to cover `days`."""
    unit = _bucket_unit(days)
    last = _bucket_start(now, unit)
    if unit == "hour":
        return [last - timedelta(hours=i) for i in range(23, -1, -1)]
    if unit == "day":
        return [last - timedelta(days=i) for i in range(days - 1, -1, -1)]
    return [last - timedelta(weeks=i) for i in range(-(-days // 7) - 1, -1, -1)]


def range_start(days: int, now: Optional[float] = None) -> float:
    """Where a `days` range begins: the start of its first bucket (a local midnight, an hour
    or a Monday), so the totals and the chart always count the same calls."""
    return _bucket_starts(days, now if now is not None else time.time())[0].timestamp()


def _series(records: list[dict], days: int, now: float) -> dict:
    unit = _bucket_unit(days)
    buckets = {s: {"calls": 0, "ok": 0, "err": 0} for s in _bucket_starts(days, now)}
    for r in records:
        b = buckets.get(_bucket_start(r["ts"], unit))
        if b is not None:
            b["calls"] += 1
            b["ok" if r.get("ok") else "err"] += 1
    return {
        "unit": unit,
        "buckets": [{"start": int(s.timestamp()), **v} for s, v in buckets.items()],
    }


def _is_swarm(r: dict) -> bool:
    return r.get("kind") in ("swarm", "preset") or r.get("workers") is not None


def _percentile_s(ms: list[int], q: float) -> float:
    """The nearest-rank `q` percentile of `ms`, in seconds (0.0 for no values)."""
    if not ms:
        return 0.0
    ordered = sorted(ms)
    rank = max(1, math.ceil(len(ordered) * q))
    return round(ordered[rank - 1] / 1000, 1)


def summarize(records: list[dict], days: Optional[int] = None, now: Optional[float] = None) -> dict:
    """Plain numbers for the table and the page. A swarm counts as one call of its own
    backend ("swarm", or "antigravity" for an image swarm); its workers are not separate
    calls here. With `days`, also the chart's `series` for that range.

    Each backend's p50_s and p90_s are nearest-rank percentiles of the same durations
    avg_s averages: an average alone hides whether most calls are quick and a few run
    long, which is what decides a sensible timeout_s."""
    by_backend: dict[str, dict] = {}
    durations: dict[str, list[int]] = defaultdict(list)
    per_day: dict[str, dict] = defaultdict(lambda: {"calls": 0, "ok": 0, "err": 0})
    per_week: dict[str, dict] = defaultdict(lambda: {"calls": 0, "ok": 0, "err": 0})
    swarms: list[dict] = []
    totals: dict[str, Any] = {"calls": 0, "ok": 0, "errors": 0, "refused": 0, "ms": 0}
    tokens: dict[str, int] = {}
    for r in records:
        ok = bool(r.get("ok"))
        for bucket in (per_day[_day(r["ts"])], per_week[_week(r["ts"])]):
            bucket["calls"] += 1
            bucket["ok" if ok else "err"] += 1
        totals["calls"] += 1
        totals["ms"] += int(r.get("ms", 0))
        if ok:
            totals["ok"] += 1
        elif r.get("cat") == "refused":
            totals["refused"] += 1
        else:
            totals["errors"] += 1
        b = by_backend.setdefault(
            r.get("backend", "?"),
            {"calls": 0, "ok": 0, "err": 0, "ms": 0, "last_err": None, "tokens": {}, "cats": {}},
        )
        b["calls"] += 1
        b["ok" if ok else "err"] += 1
        b["ms"] += int(r.get("ms", 0))
        durations[r.get("backend", "?")].append(int(r.get("ms", 0)))
        if not ok and r.get("cat") == "refused":
            b["refused"] = b.get("refused", 0) + 1
        elif not ok:
            if b["last_err"] is None or r["ts"] >= b["last_err"]["ts"]:
                b["last_err"] = {"ts": r["ts"], "cat": r.get("cat", "other")}
            b["cats"][r.get("cat", "other")] = b["cats"].get(r.get("cat", "other"), 0) + 1
        for k, v in (r.get("tok") or {}).items():
            if isinstance(v, int) and not isinstance(v, bool):
                b["tokens"][k] = b["tokens"].get(k, 0) + v
                tokens[k] = tokens.get(k, 0) + v
        if _is_swarm(r):
            swarms.append(r)
    for name, b in by_backend.items():
        b["avg_s"] = round(b["ms"] / 1000 / b["calls"], 1) if b["calls"] else 0.0
        b["p50_s"] = _percentile_s(durations[name], 0.5)
        b["p90_s"] = _percentile_s(durations[name], 0.9)
        real = b["err"] - b.get("refused", 0)  # refused calls are the caller's, not the backend's
        b["error_rate"] = round(100 * real / b["calls"]) if b["calls"] else 0
    n = totals["calls"]
    every = [ms for some in durations.values() for ms in some]
    totals["p50_s"], totals["p90_s"] = _percentile_s(every, 0.5), _percentile_s(every, 0.9)
    totals["avg_s"] = round(totals.pop("ms") / 1000 / n, 1) if n else 0.0
    totals["error_rate"] = round(100 * totals["errors"] / n) if n else 0
    totals["tokens"] = tokens
    totals["swarms"] = len(swarms)
    out = {
        "total": len(records),
        "totals": totals,
        "backends": dict(sorted(by_backend.items())),
        "days": dict(sorted(per_day.items())),
        "weeks": dict(sorted(per_week.items())),
        "swarms": sorted(swarms, key=lambda r: r["ts"], reverse=True)[:10],
    }
    if days is not None:
        out["series"] = _series(records, days, now if now is not None else time.time())
    return out


def previous(records: list[dict], days: int, now: float) -> Optional[dict]:
    """The totals of the stretch just before a `days` range, as long as the range is so far,
    for the page's "vs the days before". `records` is everything on file. None when the file
    does not reach back to its start: against a half-recorded stretch any use looks like growth."""
    start = range_start(days, now)
    before = start - (now - start)
    if not any(r["ts"] <= before for r in records):
        return None
    return summarize([r for r in records if before <= r["ts"] < start])["totals"]


def _when(ts: float) -> str:
    return datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M")


def _tok(tokens: dict) -> str:
    if not tokens:
        return "n/a"
    return "/".join(f"{tokens.get(k, 0):,}" for k in ("i", "o", "c"))


def render_table(
    summary: dict,
    days: int,
    quota: Optional[str] = None,
    recording: str = "",
) -> str:
    """The summary as chat-ready markdown. `recording` is a one-line note when recording is
    off or could not be set up; `quota` is agy's remaining-quota text, if it could be read."""
    period = "the last 24 hours" if days <= 1 else f"last {days} day(s)"
    lines = [
        f"agent-intern stats, {period} (local time). "
        "Numbers only; no prompts or answers are stored."
    ]
    if recording:
        lines.append(f"Note: {recording}")
    if not summary["total"]:
        lines.append("\nNo delegated calls recorded in this period.")
    else:
        lines += [
            "\n**Calls per backend**",
            "| backend | calls | ok | errors | avg s | p50 s | p90 s | tokens in/out/cache |",
            "|---|---|---|---|---|---|---|---|",
        ]
        for name, b in summary["backends"].items():
            lines.append(
                f"| {name} | {b['calls']} | {b['ok']} | {b['err']} | {b['avg_s']} "
                f"| {b.get('p50_s', 0.0)} | {b.get('p90_s', 0.0)} | {_tok(b['tokens'])} |"
            )
        if days <= 31:  # past a month the per-week rows say the same in a readable length
            lines += [
                "\n**Per day (local time)**",
                "| day | calls | ok | errors |",
                "|---|---|---|---|",
            ]
            lines += [
                f"| {d} | {v['calls']} | {v['ok']} | {v['err']} |"
                for d, v in summary["days"].items()
            ]
        lines += ["\n**Per week**", "| week | calls | ok | errors |", "|---|---|---|---|"]
        lines += [
            f"| {d} | {v['calls']} | {v['ok']} | {v['err']} |" for d, v in summary["weeks"].items()
        ]
        lines += ["\n**Backend health**", "| backend | error rate | last error |", "|---|---|---|"]
        for name, b in summary["backends"].items():
            last = (
                f"{b['last_err']['cat']} ({_when(b['last_err']['ts'])})"
                if b["last_err"]
                else "none"
            )
            lines.append(f"| {name} | {b['error_rate']}% | {last} |")
        if summary["swarms"]:
            lines += [
                "\n**Recent swarms**",
                "| when | kind | tasks | ok | saved answers |",
                "|---|---|---|---|---|",
            ]
            for r in summary["swarms"]:
                run = (
                    f"~/.agent-intern/runs/{r['run']}"
                    if r.get("run")
                    else "none (all fit in the reply)"
                )
                tasks = r.get("workers", "?")
                lines.append(
                    f"| {_when(r['ts'])} | {r.get('kind')} | {tasks} "
                    f"| {r.get('workers_ok', '?')} | {run} |"
                )
    if quota:
        lines += ["\n**Antigravity quota left** (read from agy, spends none)", quota]
    lines.append(
        "\nTokens show only where a backend reports them (n/a otherwise). "
        "Error categories are best effort."
    )
    return "\n".join(lines)
