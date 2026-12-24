"""Multi-channel live "watch" dashboard for the swarms.

The single-worker watch mode keys its state by run id (watch_server._WATCH_RUNS), one
shared server, per-run windows. This does the same one level up: each swarm run has
its own state in _RUNS and its own dashboard window, which lists that run's N workers
vertically — each row shows the repo, the prompt, a short snippet of the *latest*
operation, and a per-worker time bar. As there, swarms that run one after another
reuse the "main" slot and its open window, and one that starts while "main" is still
working gets an id and a window of its own.
Clicking a row (or selecting with the keyboard and pressing Enter) opens a
dedicated detail window for that agent — a chat conversation (prompt bubble → live
step trace → Markdown answer), matching the single-worker viewer.
Bound to 127.0.0.1 only. Imported lazily by swarm.py only when watch=True, so
this top-level `from server import` runs after server is fully loaded — no
circular import.
"""

from __future__ import annotations

import atexit
import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
import uuid
import webbrowser
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Optional

import proc_tree
import server
import watch_ui
from server import (
    _chromium_app_browsers,
    _detect_image_format,
    _env_truthy,
    _watch_authorized,
)
from watch_server import _ended_early, _same_start, _watch_same_origin

_MAIN = "main"
_RUNS: dict[str, dict] = {}  # run id -> that swarm's state, oldest first
_IDLE: dict = {"id": "", "started": 0.0, "timeout": 0.0, "ended": True, "workers": []}
_LOCK = threading.Lock()
_SERVER: Optional[tuple] = None  # (httpd, port)
_CF = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0

# An open dashboard polls /events a few times a second; each run keeps its last poll so
# repeated swarm runs reuse the open window instead of stacking a new one each time.
_VIEWER_ALIVE_S = 4.0

# Fixed, narrow dashboard window, tall enough for five worker cards; more scroll. Each
# concurrent dashboard opens a step further along, so none hides the one before it.
_WINDOW = (440, 720)
_WINDOW_AT = (40, 60)
_WINDOW_STEP = 36


# ------------------------------------------------------------------- state mutation
class Card(int):
    """A worker's index that also knows the swarm it belongs to.

    Two swarms can be watched at once, so an index alone does not say whose worker 0 an
    update is for. init() returns one Card per worker, holding that worker's own record,
    and the swarm runs its workers under them. A runner uses it as the plain int it is,
    and hands it back to worker_update / _append / _finish from any thread, a CLI's
    stdout reader included (which no contextvar would reach).

    `call` is the worker's own proc_tree.Call, which its Stop button ends; `run` the id of
    its swarm; `show`, if given, turns its answer into the text the windows display.
    """

    worker: dict
    call: proc_tree.Call
    run: str
    show: Optional[Callable[[int, str], str]]

    def __new__(
        cls,
        index: int,
        worker: dict,
        call: Optional[proc_tree.Call] = None,
        run: str = _MAIN,
        show: Optional[Callable[[int, str], str]] = None,
    ) -> "Card":
        card = super().__new__(cls, index)
        card.worker = worker
        card.call = call or proc_tree.Call()
        card.run = run
        card.show = show
        return card


def _evict_locked(now: float) -> None:
    """Drop finished, unwatched non-main runs so the map can't grow without bound."""
    for rid in [
        r
        for r, s in _RUNS.items()
        if r != _MAIN and s["ended"] and now - max(s["last_poll"], s["ended_at"]) > 60
    ]:
        _RUNS.pop(rid)


def init(
    labels: list[str],
    repos: list[str],
    start: float,
    prompts: Optional[list[str]] = None,
    timeout: float = 0.0,
    backends: Optional[list[str]] = None,
    models: Optional[list[str]] = None,
    show: Optional[Callable[[int, str], str]] = None,
) -> tuple[str, list[Card]]:
    """Seed a swarm's dashboard state and return (run id, one Card per worker): run the
    workers under the Cards, open_window(run id), and end(run id) when they are done.

    `labels` are the short, single-line row captions; `prompts` (optional) are the full
    untruncated prompts shown in each worker's detail window (falls back to the label
    when omitted). `timeout` is the per-worker timeout_s, used to draw each row's time
    progress bar. `backends` (optional) is the per-worker backend name shown as a small
    row badge, and `models` (optional) the per-worker model shown as a chip on the row.
    `show(index, answer)` (optional) is applied to each finished answer for display only.
    """
    parent = proc_tree.CURRENT_CALL.get()
    calls = [proc_tree.Call(parent) for _ in labels]
    workers = [
        {
            "index": i,
            "label": labels[i],
            "prompt": prompts[i] if prompts and i < len(prompts) else labels[i],
            "repo": repos[i] if i < len(repos) else "",
            "backend": backends[i] if backends and i < len(backends) else "",
            "model": (models[i] if models and i < len(models) else "") or "",
            "status": "queued",
            "elapsed": 0.0,
            "events": [],
            "answer": "",
            "image": "",
        }
        for i in range(len(labels))
    ]
    with _LOCK:
        _evict_locked(time.time())
        main = _RUNS.get(_MAIN)
        if main is not None and not main["ended"]:
            rid, last_poll = uuid.uuid4().hex, 0.0
        else:
            # keep the open window's poll time so open_window can reuse it
            rid, last_poll = _MAIN, (main["last_poll"] if main else 0.0)
        _RUNS.pop(rid, None)  # re-insert last: the newest run is the last one
        _RUNS[rid] = {
            "id": rid,
            "started": start,
            "timeout": timeout,
            "ended": False,
            "ended_at": 0.0,
            "last_poll": last_poll,
            "window": _WINDOW_AT,
            "scores": None,  # a jury's score table (see set_scores)
            "workers": workers,
            "calls": calls,  # not JSON: _snapshot leaves it out
        }
    return rid, [Card(i, w, calls[i], rid, show) for i, w in enumerate(workers)]


def end(run: str) -> None:
    """Mark a swarm finished, so the next one can take over its slot and window."""
    with _LOCK:
        st = _RUNS.get(run)
        if st is not None:
            st["ended"], st["ended_at"] = True, time.time()


def set_scores(run: str, scores: Optional[dict]) -> None:
    """Show a jury's score table (swarm_presets.scoreboard) on `run`'s dashboard."""
    with _LOCK:
        st = _RUNS.get(run)
        if st is not None:
            st["scores"] = scores


def stop_workers(run: str, started: str, index: Optional[int] = None) -> bool:
    """Stop one worker of `run`, or with no `index` every one that has not finished. False
    if there is nothing to stop, or `run` is no longer the swarm that began at `started`.

    A working one is ended by killing its agent; its runner then reports it through
    worker_finish. A queued one never starts (see swarm._run_card)."""
    with _LOCK:
        st = _RUNS.get(run)
        if st is None or not _same_start(started, st["started"]):
            return False
        calls = []
        for w, call in zip(st["workers"], st["calls"], strict=True):
            if index not in (None, w["index"]) or w["status"] not in ("queued", "working"):
                continue
            call.stopped = True
            if w["status"] == "queued":
                w["status"], w["answer"] = "stopped", "You stopped this worker before it began."
            calls.append(call)
    for call in calls:
        proc_tree.stop_call(call)
    return bool(calls)


def _run_locked(run: Optional[str]) -> Optional[dict]:
    """The state of `run`, or of the newest run when it is None."""
    if run is None:
        return next(reversed(_RUNS.values()), None)
    return _RUNS.get(run)


def _worker_locked(index: int) -> Optional[dict]:
    """The record a runner's index stands for: its Card's own, or for a bare int that
    worker of the newest run. None if there is no such worker: the viewer is best-effort,
    and an update it cannot place must not cost a finished worker its answer."""
    if isinstance(index, Card):
        return index.worker
    st = _run_locked(None)
    workers = st["workers"] if st else []
    return workers[index] if 0 <= index < len(workers) else None


def worker_update(index: int, **fields) -> None:
    with _LOCK:
        w = _worker_locked(index)
        if w is not None:
            w.update(fields)


def worker_append(index: int, events: list[dict]) -> None:
    with _LOCK:
        w = _worker_locked(index)
        if w is not None:
            w["events"].extend(events)


def worker_finish(index: int, status: str, answer: str, elapsed: float, image: str = "") -> None:
    if isinstance(index, Card):
        early = _ended_early(index.call, "worker") if status == "error" else None
        if early:
            status, answer = "stopped", early
        elif status == "done" and index.show is not None:
            try:
                answer = index.show(index, answer)
            except Exception:  # noqa: BLE001 - only the display; the raw answer will do
                pass
    with _LOCK:
        w = _worker_locked(index)
        if w is None:
            return
        w["status"] = status
        w["answer"] = answer
        w["elapsed"] = round(elapsed, 1)
        if image:
            w["image"] = image


def _snapshot(run: Optional[str] = None) -> dict:
    with _LOCK:
        st = _run_locked(run) or _IDLE
        # a cheap deep copy
        return json.loads(json.dumps({k: v for k, v in st.items() if k != "calls"}))


def _mark_poll(run: str) -> None:
    with _LOCK:
        st = _RUNS.get(run)
        if st is not None:
            st["last_poll"] = time.time()


def _allowed_images() -> set:
    with _LOCK:
        return {w["image"] for st in _RUNS.values() for w in st["workers"] if w["image"]}


# ------------------------------------------------------------------- HTTP server
def ensure_server() -> int:
    global _SERVER
    if _SERVER is not None:
        return _SERVER[1]

    class _H(BaseHTTPRequestHandler):
        def log_message(self, *a):  # silence
            pass

        def end_headers(self):  # every response, including 403 and 404
            watch_ui.send_security_headers(self)
            super().end_headers()

        def _send(self, body: bytes, ctype: str):
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):  # noqa: N802
            # Same guard as the single-run viewer: loopback Host + the process
            # token. This dashboard exposes every worker's prompt and steps at
            # once, so it is the bigger of the two leaks. See _watch_authorized.
            if not _watch_authorized(self.headers.get("Host"), self.path):
                self.send_response(403)
                self.end_headers()
                return
            from urllib.parse import parse_qs, urlparse

            q = parse_qs(urlparse(self.path).query)
            run = q.get("run", [_MAIN])[0]
            if self.path.startswith("/events"):
                if "i" not in q:  # a worker's own window is no sign the dashboard is open
                    _mark_poll(run)
                self._send(json.dumps(_snapshot(run)).encode("utf-8"), "application/json")
            elif self.path.startswith("/open"):
                try:
                    idx = int(q.get("i", ["-1"])[0])
                except ValueError:
                    idx = -1
                if 0 <= idx < len(_snapshot(run)["workers"]):
                    threading.Thread(
                        target=open_worker_window, args=(idx, run), daemon=True
                    ).start()
                self._send(b'{"ok":true}', "application/json")
            elif self.path.startswith("/worker"):
                self._send(_WORKER_HTML.encode("utf-8"), "text/html; charset=utf-8")
            elif self.path.startswith("/image"):
                # `p`, not the bare query string: the token shares the query now.
                path = q.get("p", [""])[0]
                fmt = (
                    _detect_image_format(path)
                    if path in _allowed_images() and os.path.isfile(path)
                    else None
                )
                if fmt:
                    mime = {
                        "JPEG": "image/jpeg",
                        "PNG": "image/png",
                        "GIF": "image/gif",
                        "WEBP": "image/webp",
                    }[fmt]
                    with open(path, "rb") as fh:
                        self._send(fh.read(), mime)
                else:
                    self.send_response(404)
                    self.end_headers()
            else:
                self._send(_HTML.encode("utf-8"), "text/html; charset=utf-8")

        def do_POST(self):  # noqa: N802
            # The one request that changes anything: /stop, for one worker or for all.
            from urllib.parse import parse_qs, urlparse

            url = urlparse(self.path)
            q = parse_qs(url.query)
            if not (
                _watch_authorized(self.headers.get("Host"), self.path)
                and _watch_same_origin(self.headers)
            ):
                code = 403
            elif url.path != "/stop":
                code = 404
            else:
                try:
                    idx = int(q["i"][0]) if "i" in q else None
                    ok = stop_workers(q.get("run", [""])[0], q.get("started", [""])[0], idx)
                except ValueError:
                    ok = False
                code = 204 if ok else 409
            self.send_response(code)
            self.end_headers()

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), _H)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    _SERVER = (httpd, port)
    return port


def _port() -> int:
    return ensure_server()


# ---------------------------------------------------------- viewer profile cleanup
# Every viewer window gets its own throwaway Chrome profile (see _launch). Each is tens of MB
# and its cache can hold what the page showed, so old ones are pruned at the next launch and
# this process's own are removed at exit.
_PROFILE_PREFIX = "agy_chrome_"
_PROFILE_MAX_AGE_S = 86400
_OWN_PROFILES: list[str] = []
_CLEANUP_REGISTERED = False


def _profile_in_use(path: str) -> bool:
    """True if a Chrome still seems to hold this profile: its lock file cannot be removed
    (Windows keeps `lockfile` open) or its `SingletonLock` names a live process (POSIX)."""
    lock = os.path.join(path, "lockfile")
    if os.path.exists(lock):
        try:
            os.remove(lock)
        except OSError:
            return True
    single = os.path.join(path, "SingletonLock")
    if os.path.islink(single):
        try:
            pid = int(os.readlink(single).rsplit("-", 1)[-1])
            os.kill(pid, 0)
            return True
        except (OSError, ValueError):
            pass
    return False


def _remove_profile(path: str) -> None:
    shutil.rmtree(path, ignore_errors=True)


def _prune_old_profiles(max_age_s: float = _PROFILE_MAX_AGE_S) -> None:
    """Remove `agy_chrome_*` profiles in the temp dir not touched for `max_age_s`, skipping
    any a running Chrome still holds. Best effort and silent."""
    root = tempfile.gettempdir()
    cutoff = time.time() - max_age_s
    try:
        names = os.listdir(root)
    except OSError:
        return
    for name in names:
        path = os.path.join(root, name)
        try:
            if (
                name.startswith(_PROFILE_PREFIX)
                and os.path.isdir(path)
                and not os.path.islink(path)
                and os.path.getmtime(path) < cutoff
                and not _profile_in_use(path)
            ):
                _remove_profile(path)
        except OSError:
            continue


def _cleanup_own_profiles() -> None:
    """At exit: try to remove the profiles this process made. A Chrome that is still open
    keeps its files locked on Windows; those stay for the next launch's prune."""
    for path in list(_OWN_PROFILES):
        _remove_profile(path)
    _OWN_PROFILES.clear()


def _new_profile() -> str:
    global _CLEANUP_REGISTERED
    try:
        _prune_old_profiles()
    except Exception:  # noqa: BLE001 - housekeeping must never stop a window opening
        pass
    prof = tempfile.mkdtemp(prefix=_PROFILE_PREFIX)
    _OWN_PROFILES.append(prof)
    if not _CLEANUP_REGISTERED:
        atexit.register(_cleanup_own_profiles)
        _CLEANUP_REGISTERED = True
    return prof


def _launch(url: str, w: int, h: int, x: Optional[int] = None, y: Optional[int] = None) -> None:
    """Open `url` in a chromeless --app window at a given size/position.

    Uses a fresh, dedicated --user-data-dir per window so Chrome spawns a NEW
    process that actually honors --window-size/--window-position (attaching to an
    already-running profile makes Chrome ignore those flags and reuse old bounds —
    which is why earlier windows opened too wide and stacked on top of each other).
    """
    pos = [f"--window-position={x},{y}"] if x is not None and y is not None else []
    prof = _new_profile()
    flags = [
        f"--app={url}",
        f"--window-size={w},{h}",
        f"--user-data-dir={prof}",
        "--no-first-run",
        "--no-default-browser-check",
        *pos,
    ]
    for exe in _chromium_app_browsers():
        try:
            proc_tree.popen(
                [exe, *flags],
                starts_agent=False,  # a probe, not an agent run
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=_CF,
            )
            return
        except OSError:
            continue
    try:
        webbrowser.open(url, new=1)
    except Exception:  # noqa: BLE001
        pass


def _dashboard_is_live(run: str = _MAIN) -> bool:
    """True if this run's dashboard polled /events within _VIEWER_ALIVE_S — reuse it
    rather than stacking another window."""
    with _LOCK:
        st = _RUNS.get(run)
        return st is not None and (time.time() - st["last_poll"]) < _VIEWER_ALIVE_S


def _place_window(run: str) -> tuple[int, int]:
    """Where this run's dashboard goes: a step along for each other run still working."""
    with _LOCK:
        others = sum(1 for rid, s in _RUNS.items() if rid != run and not s["ended"])
        at = (_WINDOW_AT[0] + others * _WINDOW_STEP, _WINDOW_AT[1] + others * _WINDOW_STEP)
        st = _RUNS.get(run)
        if st is not None:
            st["window"] = at
        return at


def open_window(run: str = _MAIN) -> None:
    """Open a run's thin vertical dashboard window (one compact row per worker).
    Best-effort — never raises: a viewer that cannot open must not cost the swarm.

    Reuses an already-open dashboard (detected via recent /events polls) so repeated
    swarm runs don't pile up browser windows; the open page rebuilds itself for the
    new run. A swarm that runs beside another has its own id, so it gets its own window.
    Set AGY_WATCH_ALWAYS_NEW=1 to force a fresh window each time."""
    try:
        port = _port()
        url = f"http://127.0.0.1:{port}/?run={run}&k={server._WATCH_TOKEN}"
        # Log, never print: stdout is the MCP JSON-RPC stream. The token stays out of the log.
        if _dashboard_is_live(run) and not _env_truthy("AGY_WATCH_ALWAYS_NEW"):
            server.log.debug("swarm dashboard already open on port %d; reusing it", port)
            return
        server.log.debug("swarm dashboard on http://127.0.0.1:%d", port)
        _launch(url, *_WINDOW, *_place_window(run))
    except Exception as e:  # noqa: BLE001
        server.log.warning("the swarm dashboard could not be opened: %s", type(e).__name__)


def open_worker_window(index: int, run: str = _MAIN) -> None:
    """Open a dedicated detail window for one worker, right beside its dashboard."""
    with _LOCK:
        left, top = _RUNS[run]["window"] if run in _RUNS else _WINDOW_AT
    x = left + _WINDOW[0] + 14
    y = top + index * 28  # slight cascade so multiple detail windows don't fully overlap
    url = f"http://127.0.0.1:{_port()}/worker?run={run}&i={index}&k={server._WATCH_TOKEN}"
    _launch(url, 680, 820, x, y)


# ------------------------------------------------------------------- dashboard page
# One card per worker: backend avatar + prompt + status chip, then its latest step
# and a time bar. A card is selectable (↑/↓), openable (click or Enter), and opens
# that agent's detail window beside the dashboard. The header counts workers by
# state; its clock stops once every worker has finished. Built on watch_ui's base
# styles and helpers so it matches the chat windows.
_HTML = (
    """<!doctype html><html lang="en" translate="no"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Agent Swarm</title><style>"""
    + watch_ui.BASE_CSS
    + r"""
body{display:flex;flex-direction:column;height:100vh;overflow:hidden}
header{flex:none;padding:12px 12px 11px;background:var(--glass);border-bottom:1px solid var(--bd2)}
.hrow{display:flex;align-items:center;gap:10px}
.logo{flex:none;width:30px;height:30px;border-radius:9px;display:grid;place-items:center;color:var(--onacc);background:linear-gradient(135deg,var(--green),var(--cyan));box-shadow:0 4px 16px rgb(var(--g)/.28)}
.logo svg{width:15px;height:15px}
.name{font-weight:650;font-size:14px}
.subt{font-size:11.5px;color:var(--tx3)}
.hrow .stop{margin-left:auto}.stop[hidden]+.clock{margin-left:auto}
.clock{display:flex;align-items:center;gap:6px;font-weight:600;font-size:12px;color:var(--tx2);font-variant-numeric:tabular-nums;background:var(--s2);border:1px solid var(--bd);border-radius:999px;padding:4px 11px 4px 9px;transition:all .3s}
.clock svg{width:13px;height:13px}
.clock.fin{color:var(--ctx);background:rgb(var(--c)/.09);border-color:rgb(var(--c)/.32)}
.clock.fin.bad{color:var(--rtx);background:rgb(var(--r)/.1);border-color:rgb(var(--r)/.34)}
.clock.fin.cut,.clock.lost{color:var(--atx);background:rgb(var(--a)/.1);border-color:rgb(var(--a)/.34)}
.stats{display:grid;grid-auto-flow:column;grid-auto-columns:minmax(0,1fr);gap:6px;margin-top:11px}
.stat{display:flex;align-items:baseline;gap:6px;background:var(--s1);border:1px solid var(--bd2);border-radius:9px;padding:4px 9px;transition:border-color .3s}
.stat b{font-size:15px;line-height:1.3;font-weight:700;font-variant-numeric:tabular-nums;color:var(--off);transition:color .3s}
.stat span{font-size:10.5px;color:var(--tx3)}
.stat.on.run{border-color:rgb(var(--g)/.28)}.stat.on.run b{color:var(--green)}
.stat.on.q b{color:var(--tx)}
.stat.on.ok{border-color:rgb(var(--c)/.26)}.stat.on.ok b{color:var(--cyan)}
.stat.on.cut{border-color:rgb(var(--a)/.3)}.stat.on.cut b{color:var(--amber)}
.stat.on.err{border-color:rgb(var(--r)/.3)}.stat.on.err b{color:var(--red)}
.seg{display:flex;height:4px;border-radius:4px;background:var(--s3);overflow:hidden;margin-top:10px}
.seg i{display:block;height:100%;width:0;transition:width .6s cubic-bezier(.2,.7,.2,1)}
#gdone{background:linear-gradient(90deg,var(--green),var(--cyan))}#gerr{background:var(--red)}#gcut{background:var(--amber)}
.list{flex:1;overflow:auto;padding:10px 12px 12px;display:flex;flex-direction:column;gap:8px}
.card{position:relative;flex:none;background:var(--s1);border:1px solid var(--bd);border-radius:12px;padding:10px 12px 11px;cursor:pointer;user-select:none;transition:border-color .15s,background .15s,box-shadow .15s;animation:rise .35s ease both}
.card:hover{background:var(--s2);border-color:var(--bdh)}
.card:focus-within{border-color:rgb(var(--c)/.7);box-shadow:0 0 0 3px rgb(var(--c)/.16)}.card .open:focus-visible{outline:none}
.card.error{border-color:rgb(var(--r)/.3)}
.c1{display:flex;gap:10px;align-items:flex-start}
.open{flex:1;min-width:0;margin:1px 0 0;padding:0;border:0;background:none;text-align:left;cursor:pointer}
.prompt{font-weight:600;font-size:12.5px;line-height:1.4;overflow:hidden;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;word-break:break-word}
.card.done .prompt,.card.error .prompt,.card.stopped .prompt{color:var(--tx2)}
.card .stop{padding:5px 6px;margin:-1px -2px 0 -4px}.card .stop.armed,.card .stop:disabled{padding:5px 9px}
.stc{flex:none;display:flex;align-items:center;gap:5px;font-weight:600;font-size:11px;line-height:1;padding:4px 8px;border-radius:999px;background:var(--s2);border:1px solid var(--bd);color:var(--tx3);font-variant-numeric:tabular-nums;white-space:nowrap}
.stc svg{width:11px;height:11px;animation:pop .4s ease}.stc .ring{width:9px;height:9px;border-width:1.6px}
.working .stc{color:var(--gtx);background:rgb(var(--g)/.09);border-color:rgb(var(--g)/.3)}
.done .stc{color:var(--ctx);background:rgb(var(--c)/.08);border-color:rgb(var(--c)/.28)}
.stopped .stc{color:var(--atx);background:rgb(var(--a)/.1);border-color:rgb(var(--a)/.32)}
.error .stc{color:var(--rtx);background:rgb(var(--r)/.1);border-color:rgb(var(--r)/.32)}
.c2{display:flex;align-items:center;gap:7px;margin:7px 0 0 36px;min-width:0;font-size:11.5px;color:var(--tx3)}
.last{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.last.narration{color:var(--tx2)}
.last.command{font:11px var(--mono);color:var(--tx)}.last.command b{color:var(--green);margin-right:6px}
.last.error{color:var(--rtx)}.last.stopped{color:var(--atx)}
.done .c2,.error .c2,.stopped .c2{flex-wrap:wrap}
.last.done,.last.error.end,.last.stopped{order:3;flex-basis:100%;white-space:normal;word-break:break-word;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;line-height:1.45}
.last.error.end{-webkit-line-clamp:5}.last.done{color:var(--tx2)}
.cnt{flex:none;margin-left:auto;font-size:10.5px;font-variant-numeric:tabular-nums}
.bar{height:3px;border-radius:3px;background:var(--s3);margin:9px 0 0 36px;overflow:hidden}
.bar i{display:block;height:100%;width:0;border-radius:3px;transition:width .5s linear}
.bar i.working{background:linear-gradient(90deg,rgb(var(--g)/.45),var(--green));background-size:200% 100%;animation:flow 1.2s linear infinite}
.bar i.working.warn{background:linear-gradient(90deg,rgb(var(--a)/.45),var(--amber));background-size:200% 100%}
.bar i.done{background:var(--cyan)}.bar i.error{background:var(--red)}.bar i.stopped{background:var(--amber)}
@keyframes flow{from{background-position:200% 0}to{background-position:0 0}}
.foot{flex:none;display:flex;justify-content:center;align-items:center;gap:6px;padding:7px 11px;border-top:1px solid var(--bd2);color:var(--tx3);font-size:11px;background:var(--glass)}
.foot .sep{margin:0 4px;opacity:.5}
.scores{flex:none;max-height:46vh;overflow:auto;padding:10px 12px 11px;border-top:1px solid var(--bd);background:var(--s1)}
.sch{display:flex;align-items:baseline;gap:8px;margin-bottom:6px}.sch h2{font:650 12.5px/1.4 var(--sans);margin:0}.sch span{font-size:11px;color:var(--tx3)}
.scores table{width:100%;border-collapse:collapse;font-size:12px;font-variant-numeric:tabular-nums}
.scores th,.scores td{padding:5px 6px;text-align:right;border-top:1px solid var(--bd2);white-space:nowrap}
.scores th:first-child{text-align:left;white-space:normal;padding-left:0;font-weight:500;color:var(--tx2);overflow-wrap:break-word;min-width:88px;position:sticky;left:0;background:var(--s1)}
.scores thead th{border-top:0;font-size:10.5px;font-weight:600;color:var(--tx3);vertical-align:bottom}.scores th .av{width:20px;height:20px;border-radius:6px;margin-left:auto;box-shadow:none}
.scores .role{max-width:60px;margin:3px 0 0 auto;overflow:hidden;text-overflow:ellipsis}.scores .many .role{max-width:34px}.scores .many th,.scores .many td{padding-left:3px;padding-right:3px}
.scores .mean{font-weight:650;color:var(--tx)}.scores td{color:var(--tx2)}
.scores tfoot th,.scores tfoot td{border-top:1px solid var(--bdh);font-weight:650;color:var(--tx)}
.scores .far{color:var(--atx);font-weight:650}.scores .far svg{display:inline-block;width:11px;height:11px;margin-right:3px;vertical-align:-1px;color:var(--amber)}
.scores p{margin:8px 0 0;font-size:11.5px;color:var(--tx2)}
</style></head><body>
<header>
 <div class="hrow">
  <div class="logo"><svg viewBox="0 0 16 16"><g fill="currentColor"><rect x="2" y="2" width="5" height="5" rx="1.5"/><rect x="9" y="2" width="5" height="5" rx="1.5"/><rect x="2" y="9" width="5" height="5" rx="1.5"/><rect x="9" y="9" width="5" height="5" rx="1.5" opacity=".55"/></g></svg></div>
  <div><div class="name">Agent Swarm</div><div class="subt" id="subt">connecting…</div></div>
  <button type="button" class="stop" id="stop" hidden></button>
  <div class="clock" id="clockw"><span id="clockic"></span><span id="clock">0s</span></div>
 </div>
 <div class="stats">
  <div class="stat run" id="n_working"><b>0</b><span>running</span></div>
  <div class="stat q" id="n_queued"><b>0</b><span>queued</span></div>
  <div class="stat ok" id="n_done"><b>0</b><span>done</span></div>
  <div class="stat err" id="n_error"><b>0</b><span>failed</span></div>
  <div class="stat cut" id="n_stopped" hidden><b>0</b><span>stopped</span></div>
 </div>
 <div class="seg" id="seg"><i id="gdone"></i><i id="gerr"></i><i id="gcut"></i></div>
</header>
<div class="sr" id="live" role="status"></div>
<main class="list" id="grid"></main>
<section class="scores" id="scores" aria-label="Jury scores" tabindex="0" hidden></section>
<div class="foot"><kbd>↑</kbd><kbd>↓</kbd> select<span class="sep">·</span><kbd>↵</kbd> open<span class="sep">·</span>or click a card for its full log</div>
<script>"""
    + watch_ui.BASE_JS
    + watch_ui.STOP_JS
    + r"""
const RUN=encodeURIComponent(Q.get("run")||"main");
let started=null,nWork=0,timeout=0,statuses={},fails=0,scoresKey="";
function openWorker(i){fetch("/open?run="+RUN+"&i="+i+"&k="+K,{cache:"no-store"}).catch(()=>{});}
const stopUrl=i=>()=>"/stop?run="+RUN+(i==null?"":"&i="+i)+"&started="+started+"&k="+K;
stopButton($("stop"),"Stop all","Stop every agent that has not finished",stopUrl(null));
function now(){return Date.now()/1000;}
const ends=st=>st==="done"||st==="error"||st==="stopped";
// A working worker's clock runs locally from its start time, so it moves between
// the (coarse) moments its backend reports progress.
function elapsedOf(w){return w.status==="working"&&w.started?Math.max(w.elapsed||0,now()-w.started):(w.elapsed||0);}
function setHtml(node,key,html){if(node.dataset.k!==key){node.dataset.k=key;node.innerHTML=html;}}
function build(ws){
 const g=$("grid");g.innerHTML="";statuses={};
 ws.forEach(w=>{
  const c=el("div","card "+w.status),name=w.label||("Worker "+w.index);c.id="p"+w.index;c.style.animationDelay=(w.index*45)+"ms";
  // The whole card opens the worker's window. The button in it is what a keyboard or a
  // screen reader uses; its click reaches the card like any other.
  c.onclick=()=>openWorker(w.index);
  const r1=el("div","c1"),op=el("button","open");op.type="button";op.title="Open this agent's full log";
  op.setAttribute("aria-describedby","st"+w.index+" sub"+w.index);op.appendChild(el("span","prompt",name));
  const st=el("div","stc");st.id="st"+w.index;
  const sb=stopButton(el("button","stop"),"","Stop this agent",stopUrl(w.index));sb.id="sb"+w.index;
  r1.append(avatar(w.backend||"agy"),op,st,sb);
  const r2=el("div","c2");
  if(w.model){const md=el("span","mdl",w.model);md.title="Model: "+w.model;r2.appendChild(md);}
  if(w.repo){const rp=el("span","repo",w.repo);rp.title=w.repo;r2.appendChild(rp);}
  const last=el("span","last");last.id="sub"+w.index;
  const cnt=el("span","cnt");cnt.id="cnt"+w.index;
  r2.append(last,cnt);
  const bar=el("div","bar"),fill=el("i");fill.id="rf"+w.index;bar.appendChild(fill);
  c.append(r1,r2,bar);g.appendChild(c);statuses[w.index]=w.status;
 });
}
document.addEventListener("keydown",e=>{
 if(!nWork||(e.key!=="ArrowDown"&&e.key!=="ArrowUp"))return;
 e.preventDefault();
 const cards=[...document.querySelectorAll(".card")],at=cards.indexOf(document.activeElement.closest(".card"));
 const to=at<0?0:Math.max(0,Math.min(cards.length-1,at+(e.key==="ArrowDown"?1:-1)));
 cards[to].querySelector(".open").focus();cards[to].scrollIntoView({block:"nearest"});
});
// The start of a Markdown answer as plain text: its first line that says something, which a
// heading, a rule or a code fence does not.
function firstWords(md){
 const L=String(md||"").split("\n").map(l=>l.trim()).filter(l=>l&&!/^(`{3,}|~{3,}|[-*_](\s*[-*_]){2,}$|\|?[\s:|-]+\|?$)/.test(l));
 const body=L.filter(l=>!/^(#{1,6}\s|\|)/.test(l));
 return (body.length?body:L).slice(0,3).join(" ").replace(/^(#{1,6}|>|[-*+]|\d+[.)])\s+(\[[ xX]\]\s+)?/,"")
  .replace(/\[([^\]]+)\]\([^)\s]+\)/g,"$1").replace(/(\*\*|__|~~|`)/g,"").replace(/^\|\s*|\s*\|$/g,"").replace(/\s*\|\s*/g," · ").slice(0,400);
}
// The step a card shows: the newest one, unless it is a bare "done" that only
// closes the command before it (that command is the more useful line to show).
function latestStep(evs){
 for(let i=evs.length-1;i>=0;i--){
  const e=evs[i];
  if(e.kind!=="result")return e;
  if(!/^(done|command finished)$/i.test(e.text||""))return {kind:"error",text:e.text};
 }
 return null;
}
function paintWorker(w){
 const c=$("p"+w.index);if(!c)return;
 if(statuses[w.index]!==w.status){statuses[w.index]=w.status;c.className="card "+w.status;}
 const t=elapsedOf(w),budget=w.timeout||timeout;
 const st=$("st"+w.index);
 setHtml(st,w.status,({working:RING,done:IC.check,error:IC.x,stopped:SQUARE}[w.status]||IC.clock)+"<span></span>");
 st.lastChild.textContent=w.status==="queued"?"Queued":fmtS(t);
 const sb=$("sb"+w.index);if(sb.hidden!==ends(w.status)){sb.hidden=ends(w.status);sb._rest();}
 let cls="",txt;
 if(w.status==="done"){cls="done";txt=firstWords(w.answer)||"Done";}
 else if(ends(w.status)){cls=w.status+" end";txt=(w.answer||"").trim()||"Failed";}
 else if(w.status==="working"){const e=latestStep(w.events);cls=e?e.kind:"narration";txt=e?e.text:"Starting…";}
 else txt="Waiting for a free slot…";
 const last=$("sub"+w.index);
 if(last._k!==cls+"\n"+txt){
  last._k=cls+"\n"+txt;last.className="last "+cls;last.textContent="";last.title=txt;
  if(cls==="command")last.appendChild(el("b",null,"$"));
  last.appendChild(document.createTextNode(txt));
 }
 const steps=w.events.filter(e=>e.kind!=="result").length;
 $("cnt"+w.index).textContent=steps?steps+" step"+(steps===1?"":"s"):"";
 const rf=$("rf"+w.index);
 // How much of its time budget the worker has used. Full once it ends, like the single-run
 // window's: a finished card with a nearly empty bar reads as work left undone.
 let frac=0;
 if(w.status==="working")frac=budget>0?Math.min(t/budget,.98):0.06;
 else if(ends(w.status))frac=1;
 rf.className=w.status+(w.status==="working"&&frac>.75?" warn":"");
 rf.style.width=(frac*100).toFixed(1)+"%";
 rf.parentNode.title=w.status!=="queued"&&budget>0?fmtS(t)+" of the "+fmtS(budget)+" time budget":"";
}
// A jury's scores so far, one column per juror: logo and role, since a jury may be all one backend.
const num=x=>x==null?"–":Number.isInteger(x)?String(x):x.toFixed(1);
function paintScores(d){
 const key=d?JSON.stringify(d):"";if(key===scoresKey)return;scoresKey=key;
 const box=$("scores");box.textContent="";box.hidden=!d;if(!d)return;
 const h=el("div","sch"),t=el("table",d.of>4?"many":null),hd=el("tr"),far=d.rows.filter(r=>r.flag);
 h.append(el("h2",null,"Jury scores"),el("span",null,d.lo+"–"+d.hi+" · "+d.jurors.length+" of "+d.of+" jurors scored"));
 const spread=(v,flag)=>{const c=el("td",flag?"far":null);if(flag)c.innerHTML=IC.warn;c.appendChild(document.createTextNode(num(v)));return c;};
 hd.appendChild(el("th",null,"Criterion"));
 d.jurors.forEach(j=>{const c=el("th"),a=avatar(j.backend);c.title=j.role+" · "+j.backend;a.setAttribute("role","img");a.setAttribute("aria-label",j.backend);c.append(a,el("div","role",j.role.replace(/ juror$/i,"")));hd.appendChild(c);});
 hd.append(el("th",null,"Mean"),el("th",null,"Spread"));
 const head=el("thead"),body=el("tbody"),foot=el("tfoot");head.appendChild(hd);
 d.rows.forEach(r=>{
  const tr=el("tr"),l=el("th",null,r.label);l.scope="row";l.title="Weight "+Math.round(r.weight*100)+"%";tr.appendChild(l);
  r.scores.forEach(x=>tr.appendChild(el("td",null,num(x))));
  tr.append(el("td","mean",num(r.mean)),spread(r.spread,r.flag));body.appendChild(tr);
 });
 const tot=el("tr"),l=el("th",null,"Weighted total");l.scope="row";tot.appendChild(l);
 d.jurors.forEach(j=>tot.appendChild(el("td",null,j.total.toFixed(1))));
 tot.append(el("td",null,d.mean.toFixed(1)),spread(d.spread,false));foot.appendChild(tot);
 t.append(head,body,foot);box.append(h,t);
 if(far.length)box.appendChild(el("p",null,"The jurors are "+num(d.disagree_at)+" or more points apart on "+far.map(r=>r.label).join(", ")+". Read their reasons before trusting the mean."));
}
function header(s){
 const n={working:0,queued:0,done:0,error:0,stopped:0};
 s.workers.forEach(w=>{if(w.status in n)n[w.status]++;});
 for(const k in n){const b=$("n_"+k);b.classList.toggle("on",n[k]>0);b.firstChild.textContent=n[k];}
 $("gdone").style.width=(nWork?n.done/nWork*100:0)+"%";
 $("gerr").style.width=(nWork?n.error/nWork*100:0)+"%";
 $("gcut").style.width=(nWork?n.stopped/nWork*100:0)+"%";$("n_stopped").hidden=!n.stopped;
 const fin=n.done+n.error+n.stopped,all=nWork>0&&fin===nWork,sb=$("stop");
 if(sb.hidden!==(all||!nWork)){sb.hidden=all||!nWork;sb._rest();}
 // Once every worker has finished, the clock shows when the last one did.
 let t=started?now()-started:0;
 if(all){t=0;s.workers.forEach(w=>{if(w.started)t=Math.max(t,w.started+(w.elapsed||0)-started);});}
 $("clockw").className="clock"+(all?" fin"+(n.error?" bad":n.stopped?" cut":""):"");
 setHtml($("clockic"),all?(n.error?"x":n.stopped?"cut":"ok"):"clock",all?(n.error?IC.x:n.stopped?SQUARE:IC.check):IC.clock);
 $("clock").textContent=t>0?fmtS(t).replace(/\.\ds$/,"s"):"0s";
 const kinds=new Set(s.workers.map(w=>bkName(w.backend)));
 $("subt").textContent=nWork+" agent"+(nWork===1?"":"s")+" · "+kinds.size+" backend"+(kinds.size===1?"":"s")+(all?" · finished":"");
 announce(fin?fin+" of "+nWork+" agents finished"+(n.error?", "+n.error+" failed":"")+(n.stopped?", "+n.stopped+" stopped":""):"");
 document.title=(all?(n.error?"✗ ":n.stopped?"■ ":"✓ "):"● ")+fin+"/"+nWork+" · Agent Swarm";
}
async function tick(){
 let s=null;
 try{const r=await fetch("/events?run="+RUN+"&k="+K,{cache:"no-store"});if(r.ok)s=await r.json();}catch(e){}
 if(!s){
  if(++fails>=3){
   $("clockw").className="clock lost";setHtml($("clockic"),"lost",IC.warn);
   $("clock").textContent="Disconnected";document.title="⚠ Agent Swarm";
  }
  setTimeout(tick,fails>=3?2000:400);return;
 }
 fails=0;
 if(s.started!==started){started=s.started;nWork=s.workers.length;timeout=s.timeout||0;build(s.workers);}
 s.workers.forEach(paintWorker);
 paintScores(s.scores);
 header(s);
 setTimeout(tick,400);
}
tick();
</script></body></html>"""
)


# Dedicated single-worker detail page (opened when a card is clicked / Enter): the
# same chat window as the single-run viewer (watch_ui), fed from this dashboard's
# /events by the worker's index — its prompt, live step timeline, then the answer
# or image.
_WORKER_HTML = watch_ui.page(
    "Agent Intern",
    r"""
const IDX=parseInt(Q.get("i")||"0",10),RUN=encodeURIComponent(Q.get("run")||"main");
let started=null,seen=0,fin=false,fails=0;
initStop("Stop this agent",()=>"/stop?run="+RUN+"&i="+IDX+"&started="+started+"&k="+K);
function rebuild(w,back){
 resetChat();seen=0;fin=false;
 if(!w){emptyState("Worker "+IDX+" is not part of the current swarm");return;}
 userBubble(w.prompt||w.label||"","Claude");
 newTrace(back==="codex");
}
async function tick(){
 let s=null;
 try{const r=await fetch("/events?run="+RUN+"&i="+IDX+"&k="+K,{cache:"no-store"});if(r.ok)s=await r.json();}catch(e){}
 if(!s){if(++fails>=3&&!fin)setState("lost");}
 else{
  fails=0;
  const w=s.workers[IDX],back=w?bkName(w.backend):"agy";
  if(w){
   TITLE="Intern · "+(w.repo?w.repo+" · ":"")+(w.label||("Worker "+IDX));
   setAgent(w.backend,w.repo,w.model);
  }
  if(s.started!==started){started=s.started;rebuild(w,back);}
  if(!w)setState("idle");
  else{
   for(let i=seen;i<w.events.length;i++)addStep(w.events[i]);
   seen=w.events.length;
   if(w.status==="queued")setState("queued",{stop:true});
   else if(w.status==="working")setState("working",{start:w.started,timeout:w.timeout||s.timeout,elapsed:w.elapsed,stop:true});
   else{if(!fin){fin=true;showResult(w,back);}setState(w.status,{elapsed:w.elapsed});}
  }
 }
 setTimeout(tick,fin?1500:fails>=3?2000:400);
}
tick();
""",
)
