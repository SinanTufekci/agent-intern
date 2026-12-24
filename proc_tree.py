"""Kill a spawned CLI *and everything it spawned* when its timeout fires.

Every backend this server bridges runs its real work one or two process
generations below the PID we hold: on Windows the thing on `PATH` is an npm
`.CMD` shim, so `CreateProcess` runs `cmd.exe` and the actual binary is a
GRANDchild; on POSIX the CLI's node entrypoint execs a compiled binary, and any
`bash`-style tool the agent itself uses adds another generation. Killing only the
direct child therefore does not stop the work — it orphans it.

Two distinct failure modes follow, and both were observed live rather than
reasoned about:

* **Windows: the call never returns.** The orphan still holds the write end of
  our stdout pipe, and `subprocess.run(timeout=...)` calls `communicate()` a
  second time after killing — re-reading a pipe nobody will ever close. Measured
  in the opencode bridge: a 270 s timeout returned after **396 s**, and only
  because the orphan was killed by hand.
* **POSIX: the deadline silently means nothing.** `subprocess.run` reaps the
  direct child and raises on schedule, so the caller gets an answer — but the
  real worker keeps running, burning the user's quota with no way to ever
  collect a result. Reported from macOS in issue #4: one `codex_ask` left a
  `zsh -c` wrapper, the node `codex` entrypoint and the compiled
  `aarch64-apple-darwin` binary all alive well past `timeout_s`, and all three
  had to be `kill -9`'d by hand.

The opencode bridge fixed this for itself in 0.30.0. Everything here is that
fix, hoisted out so the other seven spawn paths cannot drift back — a `killpg`-
only helper would have left the Windows hang, which is this project's primary
platform and its worse failure mode, completely unaddressed.
"""

from __future__ import annotations

import contextvars
import errno
import os
import platform
import re
import shutil
import signal
import subprocess
import threading
from typing import Optional

import stats

# SIGKILL is POSIX-only. The getattr keeps this module importable on Windows
# (which has no SIGKILL) so the POSIX branch stays unit-testable there rather
# than only on the platforms that execute it. SIGTERM is never the intent and
# never runs where SIGKILL exists.
KILL_SIGNAL = getattr(signal, "SIGKILL", signal.SIGTERM)

# How long to wait for a tree we have just SIGKILLed to actually be gone. This
# is a bound, not a requirement: if a survivor still holds a pipe we return
# anyway rather than inheriting its lifetime — the whole point is that the
# caller's deadline is real.
REAP_GRACE_S = 15


def no_window_kwargs() -> dict:
    """Keep the `taskkill` helper process from flashing a console on Windows."""
    if os.name == "nt":
        return {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)}
    return {}


def kill_tree(proc: subprocess.Popen) -> None:
    """Kill `proc` and every process it spawned. Never raises.

    `taskkill /T` walks the tree on Windows, which is the only thing that reaches
    the npm shim's grandchild. Elsewhere we signal the process group that each
    bridge's `_spawn_kwargs()` created with `start_new_session=True`, which
    catches the CLI's own compiled binary and anything its tools left behind.
    Both paths finish with a plain `proc.kill()`, which is the only one that can
    be trusted to have run at all.

    ⚠️ The POSIX branch assumes `proc` was spawned with `start_new_session=True`.
    A child spawned without it is still in OUR process group, and `killpg` would
    then take out this server rather than the CLI. Every call site passes the
    bridge's `_spawn_kwargs()`; a test guards that they keep doing so.
    """
    if os.name == "nt":
        try:
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                timeout=REAP_GRACE_S,
                **no_window_kwargs(),
            )
        except (OSError, subprocess.SubprocessError):
            pass  # fall through to the plain kill below
    else:
        try:
            os.killpg(os.getpgid(proc.pid), KILL_SIGNAL)
        except (OSError, AttributeError):
            pass  # already reaped, or no process groups here
    try:
        proc.kill()
    except OSError:
        pass


# ----------------------------------------------------------------- Windows batch shims
#
# A `.cmd`/`.bat` file cannot be executed directly: `CreateProcess` runs it as
# `cmd.exe /c "<file> <args>"`, so every argument is re-parsed by cmd.exe — with
# `%var%` expansion, `!var!` expansion when the shim enables delayed expansion, and
# `&`/`|`/`<`/`>` as command separators. Python's `list2cmdline` quotes for the
# MSVCRT parser, not for cmd.exe, and cmd.exe does not honour its backslash-escaped
# quotes. So an argument such as `x" & calc & "` closes the quote early and the rest
# RUNS AS A COMMAND — verified live against a shim. The prompt is exactly such an
# argument, and it can carry text Claude read from an untrusted file or web page.
# That escapes every `sandbox` setting: the command runs in the shim's cmd.exe, on
# the host, before the agent (and its sandbox) ever starts.
#
# Correct escaping for cmd.exe is possible only for some inputs (Rust's fix for the
# same bug, CVE-2024-24576, refuses the rest). Two defences instead:
#   1. each bridge resolves its shim to the real executable where it can
#      (`npm_shim_target` below; cursor and muse have their own launch paths), so
#      cmd.exe is never involved;
#   2. `check_args` refuses to hand any metacharacter to a shim that is still left,
#      turning a would-be injection into a clear error. Every spawn goes through
#      `run_captured` / `popen` below, which call it — a test guards that.
BATCH_SUFFIXES = (".cmd", ".bat")
CMD_METACHARS = frozenset('"%!^&|<>\r\n')


def is_batch_file(executable: str) -> bool:
    """True when `executable` is a .cmd/.bat file, which Windows runs via cmd.exe."""
    return str(executable).lower().endswith(BATCH_SUFFIXES)


def check_args(args: list[str], windows: Optional[bool] = None) -> None:
    """Refuse to pass cmd.exe metacharacters to a batch-file shim. Never mutates.

    A no-op off Windows and for real executables. Raises ValueError naming the
    offending characters, so the caller fails loudly instead of running whatever the
    argument smuggled in. See the note above for why escaping is not attempted.
    `windows` defaults to the real platform; tests pass it rather than faking os.name.
    """
    if windows is None:
        windows = os.name == "nt"
    if not windows or not args or not is_batch_file(args[0]):
        return
    for arg in args[1:]:
        bad = sorted(set(str(arg)) & CMD_METACHARS)
        if bad:
            shown = ", ".join(repr(c) for c in bad)
            raise ValueError(
                f"refusing to run {args[0]!r}: it is a batch-file shim, which Windows runs "
                f"through cmd.exe, and an argument contains characters cmd.exe would "
                f"interpret ({shown}) — that is how a prompt injects a shell command. "
                f"Point the backend's *_BIN env var at the real executable instead."
            )


def _shim_launch(shim: str) -> list[str]:
    """The quoted tokens of the line an npm cmd-shim launches its program on.

    npm's shims end in that line, the one that forwards `%*`. A token spelled from
    `%dp0%` (the shim's own directory) comes back as an absolute path; any other
    token, such as `%_prog%`, comes back as written. [] when `shim` isn't a
    readable .cmd/.bat or has no such line.

    Only that line is read, never the rest: a node-script shim also quotes
    `"%dp0%\\node.exe"` in the `IF EXIST` that picks the interpreter, and where
    node.exe sits next to the shim (nvm-windows, the nodejs folder as the global
    prefix) that would read as the program itself.
    """
    if not is_batch_file(shim):
        return []
    try:
        with open(shim, encoding="utf-8", errors="replace") as f:
            lines = f.read().splitlines()
    except OSError:
        return []
    launch = next((ln for ln in reversed(lines) if ln.rstrip().endswith("%*")), "")
    base = os.path.dirname(os.path.abspath(shim))
    tokens = []
    for quoted in re.findall(r'"([^"]+)"', launch):
        for prefix in ("%dp0%", "%~dp0"):
            if quoted.lower().startswith(prefix):
                # The shim spells its path with backslashes; "/" joins correctly on
                # every OS, so the resolution is testable off Windows too.
                rel = quoted[len(prefix) :].replace("\\", "/").lstrip("/")
                quoted = os.path.normpath(os.path.join(base, rel))
                break
        tokens.append(quoted)
    return tokens


def npm_shim_target(shim: str) -> Optional[str]:
    """The native .exe an npm cmd-shim launches, or None if it isn't one.

    npm's generated shims end in a line like
        "%dp0%\\node_modules\\opencode-ai\\bin\\opencode.exe"   %*
    where `%dp0%` is the shim's own directory. When the target is a real `.exe`,
    launching it directly behaves identically minus cmd.exe — so the prompt never
    meets cmd's parser. A shim that runs `node script.js` gives None here; see
    npm_shim_script, and each bridge's own knowledge of what its script launches.
    """
    tokens = _shim_launch(shim)
    if tokens and tokens[0].lower().endswith(".exe") and os.path.isfile(tokens[0]):
        return tokens[0]
    return None


def npm_archs() -> list[str]:
    """CPU names in node's `process.arch` spelling, this machine's first.

    npm installs the platform package for the arch of the NODE it ran under, which
    on Windows on Arm may be x64 under emulation, so a caller looking for that
    package should try every name in turn rather than only the native one.
    """
    names = {"amd64": "x64", "x86_64": "x64", "arm64": "arm64", "aarch64": "arm64"}
    native = names.get(platform.machine().lower())
    return [native] + [a for a in ("x64", "arm64") if a != native] if native else ["x64", "arm64"]


def npm_shim_script(shim: str) -> Optional[str]:
    """The .js file an npm cmd-shim runs with node, or None if it isn't one.

    Such a shim ends in
        "%_prog%"  "%dp0%\\..\\@github\\copilot\\npm-loader.js" %*
    Where the script only finds and starts a native binary (codex's and copilot's
    do), the bridge can start that binary itself and leave cmd.exe out. Which
    binary, and how to start it, is the bridge's to say, since npm can't.
    """
    tokens = _shim_launch(shim)
    if len(tokens) >= 2 and tokens[0].lower() == "%_prog%":
        script = tokens[1]
        if script.lower().endswith((".js", ".mjs", ".cjs")) and os.path.isfile(script):
            return script
    return None


# --- nesting depth --------------------------------------------------------------
# A backend can load MCP servers of its own, this one included, so an agent this
# server starts could call agent-intern again, which starts another agent, and so on.
# Every child gets AGENT_INTERN_DEPTH = this server's depth + 1, and a server at
# MAX_DEPTH or deeper starts nothing: host -> agent -> agent is as deep as it goes.
# It lives here because every spawn in the project goes through popen().
DEPTH_ENV = "AGENT_INTERN_DEPTH"
MAX_DEPTH = 2


class NestingTooDeep(RuntimeError):
    """Raised instead of spawning when this server is already MAX_DEPTH deep."""


def current_depth(env=None) -> int:
    """This process's nesting depth: AGENT_INTERN_DEPTH, 0 when unset or garbled."""
    raw = (os.environ if env is None else env).get(DEPTH_ENV, "")
    try:
        return max(0, int(str(raw).strip() or 0))
    except ValueError:
        return 0


def nesting_refusal(depth: int) -> str:
    """The message a too-deep server gives instead of starting a process."""
    return (
        f"agent-intern is nested {depth} agents deep ({DEPTH_ENV}={depth}): an agent "
        "it started has loaded it again. It refuses to start another one, so a chain "
        f"of agents cannot recurse without end (limit {MAX_DEPTH}). Do this step "
        "yourself instead of delegating it."
    )


# The backends' CLIs: executable name -> (backend, the variable that overrides its
# path). A start that fails because one of these is missing is reported by name, with
# the install hint `agent-intern doctor` gives, instead of the bare OS error: on
# Windows that is "[WinError 2] The system cannot find the file specified", in the
# system's language, naming neither the program nor the fix.
CLIS: dict[str, tuple[str, str]] = {
    "agy": ("antigravity", "AGY_BIN"),
    "codex": ("codex", "CODEX_BIN"),
    "copilot": ("copilot", "COPILOT_BIN"),
    "cursor-agent": ("cursor", "CURSOR_BIN"),
    "claude": ("claude", "CLAUDE_BIN"),
    "grok": ("grok", "GROK_BIN"),
    "kimi": ("kimi", "KIMI_BIN"),
    "muse": ("muse", "MUSE_BIN"),
    "opencode": ("opencode", "OPENCODE_BIN"),
}


class CliNotFound(FileNotFoundError):
    """A backend's CLI could not be started: its executable is not there.

    A FileNotFoundError, so every probe that already reads an OSError as "not
    installed" (the `*_status` rows, doctor) keeps doing so. str() is the whole
    message, without the "[Errno 2]" prefix, because it reaches the host model as
    the tool's error text."""

    def __init__(self, message: str, filename: str):
        super().__init__(errno.ENOENT, message, filename)
        self.message = message

    def __str__(self) -> str:
        return self.message


def _install_hint(backend: str, var: str) -> str:
    """doctor's install hint for `backend`, so both say the same thing."""
    try:
        import doctor  # imported here: it imports server, and only a failed start needs it

        hint = doctor._CHECKS[backend][2]
    except Exception:  # noqa: BLE001 - the hint is a courtesy; the error must still go out
        hint = f"install it so it is on PATH, or set {var}"
    hint = hint.replace(f"set {var}", f"set {var} to its full path", 1)
    return hint[:1].upper() + hint[1:]


def not_found_error(cli: str, tried: str) -> CliNotFound:
    """The error for CLI `cli` (a key of CLIS) missing at `tried`, the path or name
    the bridge used."""
    backend, var = CLIS[cli]
    return CliNotFound(
        f"{cli} was not found (tried '{tried}'). {_install_hint(backend, var)}. After "
        f"that, restart the MCP host (the server reads PATH and {var} when it starts) "
        "and run `uvx agent-intern doctor` to check.",
        tried,
    )


def cli_for(executable: str) -> Optional[str]:
    """The key of CLIS that `executable` starts, or None if it is none of them.

    An override variable naming exactly this path counts first, so a renamed binary
    (CODEX_BIN=D:/tools/codex-nightly.exe) is still recognised; otherwise the file
    name without its extension, case-insensitively."""
    for cli, (_, var) in CLIS.items():
        override = os.environ.get(var)
        if override and os.path.normcase(override) == os.path.normcase(executable):
            return cli
    stem = _parts(executable)[-1:]
    return stem[0] if stem and stem[0] in CLIS else None


def _parts(path: str) -> list[str]:
    """`path`'s components, lowercased, the last without its extension; either slash."""
    parts = [p for p in path.replace("\\", "/").split("/") if p]
    if parts:
        parts[-1] = os.path.splitext(parts[-1])[0]
    return [p.lower() for p in parts]


def resolve_workspace(ws: Optional[str]) -> str:
    """The absolute directory a backend runs in: `ws` with `~` expanded, or the
    server's cwd when `ws` is omitted.

    A given `ws` must already be a directory; this raises ValueError otherwise. It
    used to be created, so a typo or an unexpanded `~/proj` gave the agent an empty
    directory to look at, and it answered as if the repo were empty."""
    if not ws:
        return os.getcwd()
    path = os.path.abspath(os.path.expanduser(ws))
    if os.path.isdir(path):
        return path
    # Quoted, not repr(): repr doubles every backslash in a Windows path.
    shown = f"'{ws}'" if path == ws else f"'{ws}' ({path})"
    what = "is not a directory" if os.path.exists(path) else "does not exist"
    raise ValueError(
        f"workspace {shown} {what}. Pass the project directory as an absolute path "
        f"(the server's cwd is '{os.getcwd()}'). If you meant a new project, create the "
        "directory first."
    )


def cli_missing(executable: str) -> bool:
    """True when `executable` is neither a file nor found on PATH."""
    return not (os.path.isfile(executable) or shutil.which(executable))


def popen(args: list[str], *, starts_agent: bool = True, **popen_kwargs) -> subprocess.Popen:
    """`subprocess.Popen` behind the batch-shim check and the nesting guard. Use this,
    never Popen directly.

    The child's env (the `env` given, else this process's) carries
    AGENT_INTERN_DEPTH one deeper. At MAX_DEPTH an agent run is refused
    (NestingTooDeep). `starts_agent=False` marks a spawn that only probes (`--version`,
    an auth or model-list check) or opens a viewer: it runs at any depth, so status
    and doctor keep working where delegation is refused. The default is guarded,
    so a new call site that forgets the flag errs on the safe side. With a `cwd`, an
    inherited PWD is set to it.

    A backend CLI that is not installed raises CliNotFound, which names it and says
    how to install it (see CLIS)."""
    check_args(args)
    depth = current_depth()
    if starts_agent and depth >= MAX_DEPTH:
        stats.note_flag("nesting")
        raise NestingTooDeep(nesting_refusal(depth))
    call = CURRENT_CALL.get()
    if starts_agent and call is not None and call.is_cancelled():
        stats.note_flag("cancelled")
        raise CallCancelled("the tool call was cancelled before the agent started")
    env = popen_kwargs.get("env")
    env = {**(os.environ if env is None else env), DEPTH_ENV: str(depth + 1)}
    # A shell exports PWD and we inherit it, but `cwd` moves only the process. opencode 2.x
    # believes PWD, so it ran in the directory the host was started from, not the workspace.
    cwd = popen_kwargs.get("cwd")
    if cwd is not None and "PWD" in env:
        env["PWD"] = os.path.abspath(cwd)
    popen_kwargs["env"] = env
    try:
        proc = subprocess.Popen(args, **popen_kwargs)
    except FileNotFoundError as e:
        named = _not_found(e, args, popen_kwargs.get("cwd"))
        if named is e:
            raise
        if starts_agent:
            stats.note_flag("not_installed")
        raise named from e
    if starts_agent:
        _register(proc, call)
    return proc


# ----------------------------------------------------------------- live agent processes
#
# Every agent run popen starts is recorded here until it exits, so that a run nobody
# is waiting for any more can be stopped:
#   * a CANCELLED tool call (the host's notifications/cancelled, or the user pressing
#     Esc) only cancels the asyncio task; the worker thread and its CLI would run on
#     to their own timeout, spending quota and possibly writing files. The call's
#     runner (server._run_with_progress) sets CURRENT_CALL before handing the work to
#     a thread (asyncio.to_thread copies the context, so popen sees it there) and
#     calls cancel_call when it is cancelled;
#   * the SERVER STOPPING (stdin closed, interpreter exit): kill_all.
# Probes and viewer windows (starts_agent=False) are not recorded: they are short,
# and a browser window the user opened must outlive the server.


class Call:
    """One tool call, or one worker of a swarm. The processes started while it is
    CURRENT_CALL belong to it, and to its `parent`: cancelling a swarm's call stops every
    worker, while one worker's own Call can be stopped without touching the others."""

    def __init__(self, parent: Optional["Call"] = None) -> None:
        self.parent = parent
        self.cancelled = False
        self.stopped = False  # by the user, from a watch window (see stop_call)

    def within(self, other: "Call") -> bool:
        """Whether this is `other` or one of its descendants."""
        call: Optional[Call] = self
        while call is not None:
            if call is other:
                return True
            call = call.parent
        return False

    def is_cancelled(self) -> bool:
        """Whether this call, or one it belongs to, was cancelled."""
        call: Optional[Call] = self
        while call is not None:
            if call.cancelled:
                return True
            call = call.parent
        return False


class CallCancelled(RuntimeError):
    """Raised instead of starting an agent for a call that was already cancelled."""


CURRENT_CALL: contextvars.ContextVar[Optional[Call]] = contextvars.ContextVar(
    "agent_intern_call", default=None
)

# id(proc) -> (proc, the Call it belongs to or None). Keyed by id because a test's
# fake Popen need not be hashable.
_LIVE: dict[int, tuple[subprocess.Popen, Optional[Call]]] = {}
_LIVE_LOCK = threading.Lock()


def _prune_locked() -> None:
    """Forget processes whose owner has already seen them exit."""
    for key in [k for k, (p, _) in _LIVE.items() if getattr(p, "returncode", None) is not None]:
        del _LIVE[key]


def _register(proc: subprocess.Popen, call: Optional[Call]) -> None:
    with _LIVE_LOCK:
        _prune_locked()
        _LIVE[id(proc)] = (proc, call)
        late = call is not None and call.is_cancelled()
    if late:  # the call was cancelled while this process was starting
        _kill_procs([proc])


def _unregister(proc: subprocess.Popen) -> None:
    with _LIVE_LOCK:
        _LIVE.pop(id(proc), None)


def live_processes(call: Optional[Call] = None) -> list:
    """The recorded agent processes still running (of `call`, if given)."""
    with _LIVE_LOCK:
        _prune_locked()
        return [p for p, c in _LIVE.values() if call is None or (c and c.within(call))]


def _kill_procs(procs: list) -> int:
    """kill_tree each process that is still running; the number killed."""
    killed = 0
    for proc in procs:
        try:
            running = proc.poll() is None
        except Exception:  # noqa: BLE001 - an odd handle must not stop the others
            running = False
        if running:
            kill_tree(proc)
            killed += 1
        _unregister(proc)
    return killed


def cancel_call(call: Call, wait: bool = True) -> int:
    """Stop every agent process `call` started, and any it would still start.

    Returns how many were found running. `wait=False` does the killing on a daemon
    thread, for an event loop that must not block on taskkill."""
    with _LIVE_LOCK:
        call.cancelled = True  # under the lock, so _register sees it or we see the proc
        _prune_locked()
        procs = [p for p, c in _LIVE.values() if c is not None and c.within(call)]
    if wait:
        return _kill_procs(procs)
    if procs:
        threading.Thread(target=_kill_procs, args=(procs,), daemon=True).start()
    return len(procs)


def stop_call(call: Call) -> int:
    """cancel_call for the user's Stop button: also marks the call `stopped`, so its
    runner can say the user ended it instead of reporting the kill as a crash."""
    call.stopped = True
    return cancel_call(call, wait=False)


def kill_all() -> int:
    """Stop every recorded agent process: the server is going away. Never raises."""
    with _LIVE_LOCK:
        procs = [p for p, _ in _LIVE.values()]
    return _kill_procs(procs)


def _not_found(e: FileNotFoundError, args: list, cwd) -> FileNotFoundError:
    """CliNotFound for `e` when it means a backend CLI is missing, else `e` itself.

    POSIX names the missing file in e.filename; Windows leaves it None. A missing
    cwd is the other way Popen raises this (POSIX, filename = the cwd), and that is
    not a missing CLI, so it passes through unchanged."""
    if isinstance(e, CliNotFound) or not args:
        return e
    exe = os.fsdecode(args[0])
    if e.filename not in (None, exe) or (cwd is not None and not os.path.isdir(cwd)):
        return e
    cli = cli_for(exe)
    if cli is None and _parts(exe)[-1:] == ["node"] and len(args) > 1:
        # A CLI the bridge launches as `node <its script>` (cursor's index.js, an npm
        # shim's target): its install dir is gone, node.exe with it.
        cli = next((p for p in reversed(_parts(os.fsdecode(args[1]))) if p in CLIS), None)
    return e if cli is None else not_found_error(cli, exe)


def run_captured(
    args: list[str],
    *,
    timeout: float,
    starts_agent: bool = True,
    **popen_kwargs,
) -> subprocess.CompletedProcess:
    """`subprocess.run(capture_output=True, timeout=...)` that honours its deadline.

    A drop-in for the blocking bridge calls: stdout and stderr are captured for
    you (do not pass `capture_output`), and the result is a real
    `CompletedProcess`, so `.returncode` / `.stdout` / `.stderr` downstream are
    unchanged.

    The difference is what happens on timeout. `subprocess.TimeoutExpired` is
    raised exactly as `subprocess.run` would raise it — but the process TREE is
    reaped first, so the grandchild can neither outlive the deadline nor hold our
    pipes open. Reading the pipes only *after* the tree is dead is what makes the
    second read terminate; that ordering is the fix, not a detail of it.
    """
    proc = popen(
        args,
        starts_agent=starts_agent,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        **popen_kwargs,
    )
    try:
        out, err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        kill_tree(proc)
        out, err = _drain(proc)
        if starts_agent:
            stats.note_flag("timeout")
        raise subprocess.TimeoutExpired(args, timeout, output=out, stderr=err) from None
    finally:
        _unregister(proc)
    if starts_agent:
        stats.note_exit(proc.returncode)  # for the usage statistics; never raises
    return subprocess.CompletedProcess(args, proc.returncode, out, err)


def _drain(proc: subprocess.Popen) -> tuple[Optional[str], Optional[str]]:
    """Collect whatever the killed tree already wrote, without blocking forever."""
    try:
        return proc.communicate(timeout=REAP_GRACE_S)
    except subprocess.TimeoutExpired:
        # Something is still holding a pipe despite the kill. Report the timeout
        # with no partial output rather than hanging on it — an incomplete
        # diagnostic beats an unbounded wait.
        return None, None
