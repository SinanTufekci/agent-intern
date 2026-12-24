"""Antigravity CLI (agy) bridge — fastmcp server.

Exposes Antigravity CLI as MCP tools so Claude Code (or any MCP host) can
use it as a sub-agent. Historically agy had a headless print-mode "stdout bug"
(verified broken through 1.0.14): `agy -p` wrote its progress/answer to the
controlling terminal (TTY/console) directly, NOT to its stdout file descriptor
— so a captured-stdout read got nothing, and the bridge read the real response
from agy's own transcript files instead. agy 1.0.15 FIXED this on Windows: `-p`
now writes the clean final answer straight to stdout in a non-TTY subprocess
(verified empirically — stdout carries only the answer, no tool-calling
narration). So _run_agy now PREFERS stdout when present and falls back to
transcript-scraping only when stdout is empty (older agy, non-Windows per the
1.0.15 changelog, or a --sandbox run). As of agy 1.1.8 that stdout is a structured
JSON result object rather than bare text — see the structured-output note below.
The bridge still detaches agy from the
host's controlling terminal when spawning it (see _spawn_kwargs), which prevents
the pre-1.0.15 terminal leak into the host TUI and is harmless on 1.0.15+.
State-file layout and transcript schema re-verified on agy 1.0.15.

Auth: piggybacks on whatever credential store `agy` itself uses on the host
OS (Windows Credential Manager, macOS Keychain, libsecret on Linux). User
must have logged in interactively at least once via the Antigravity IDE or
`agy -i`. Uses the same AI Pro quota. The bridge itself only does cross-
platform filesystem reads under `~/.gemini/antigravity-cli/`.

Model: defaults to agy's settings.json "model" field, and to agy's own default
where that is unset (gemini-4-neon-high on agy 1.5.20 and 1.6.4, checked in a clean HOME).
agy 1.0.5 added a --model flag (and a `models` subcommand); through
~1.0.14 switching to a DIFFERENT model in -p HUNG the call (verified on 1.0.5:
the active label returned in seconds, any other hung >60s), so the bridge kept
its distance. Re-verified on 1.0.16 that the hang is FIXED: `agy -p --model
"<label>"` switches the model and returns in seconds (a Claude label answered as
Anthropic Claude, a Gemini label as Gemini). So antigravity_ask/continue and the
antigravity swarm path now take an optional `model`. Unknown labels: through
1.1.1 agy SILENTLY IGNORED an unknown --model, falling back to the settings.json
default with NO error; 1.1.2 changed -p to hard-fail with a non-zero exit that
lists the valid labels (interactive sessions keep the fallback-with-warning).
The bridge still validates a requested label against `agy models` (via
validate_model) and raises on a typo — that now fails fast WITHOUT spending an
agy call, and keeps the guard meaningful on pre-1.1.2 agy where a typo would
otherwise run the wrong model silently. When the label list can't be read (agy
missing, models call failed) validation is skipped and the label passes through
unchecked. `agy models` itself must be
run with stdin closed (it blocks on an interactive terminal otherwise), same as
-p is spawned with DEVNULL stdin.

Model SLUGS (agy 1.1.5, list re-checked live on 1.6.4) — the label format CHANGED
and every old example is now invalid. 1.1.5 introduced "stable, user-facing model
slugs" that the /model picker shows and --model accepts, and `agy models` emits
those slugs (bare through 1.1.10; as `<slug>\t<human label>` from 1.1.11 on — see
_parse_models_output). The live list (re-read on 1.6.4, AI Pro login) is:
gemini-4-neon-{low,medium,high,xhigh}, gemini-4-carbon-{low,medium,high},
gemini-helium-{low,medium,high,xhigh},
gemini-4-hydrogen-{low,medium,high,xhigh}, gemini-pro-orchestrator,
gemini-pro-orchestrator-neon, claude-opus-5-5-{low,medium,high},
claude-sonnet-5-5-{low,medium,high}. 1.1.6 ADDED the gemini-3.6-flash family and
moved the settings.json default to it, the gemini-3.7-flash family arrived by
1.1.16 and took the default in turn, and 1.1.25 added gemini-3.8-flash and moved
the default onto THAT (verified live through this bridge: a call passing no
`model` at all answered "Gemini 3.8 Flash"). Somewhere between 1.2.11 and 1.3.5
the catalog shrank: gemini-3.7-flash, gemini-3.6-flash, gemini-3.1-pro,
claude-sonnet-4-6 and claude-opus-4-6-thinking went, the two Claude 5.5 families
came in, each with three effort variants, and no changelog entry says so. The
default stayed on Gemini 3.8 Flash (High). By 1.4.12 the gemini-4-argon family
had arrived, and with no model in settings.json agy picked Gemini 4 Argon
(Medium); by 1.5.20 the Neon and Carbon families were in and the default was
gemini-4-neon-high, and by 1.6.4 Argon, 3.8 Flash and gpt-oss-120b had left
again.

Two things about the 3.8 arrival are worth keeping. Its changelog entry scopes it
to "when connecting with a `GEMINI_API_KEY`", but it is in the catalog on the
ordinary AI Pro browser-auth path too — `agy models` lists all three effort
variants there, and `--model gemini-3.8-flash-high` round-tripped clean through
the bridge. And the same release quietly DROPPED the entire gemini-3.5-flash
family, which NO changelog entry mentions (1.1.22 still named 3.5 Flash in a fix,
and it was live on 1.1.20), so every 3.5 example in these docs had silently become
a guaranteed rejection. Neither move needed a code change, because validate_model
reads the live list rather than a baked-in one; what rots is precisely this
paragraph, and a docstring naming a superseded default is how a caller ends up
reasoning about the wrong model. That rot is what DOCUMENTED_AGY_MODELS in
test_server.py exists to catch, and it caught this one from both sides — a
documented slug agy had dropped, and a live family the docs never mentioned.

The old human labels ("Gemini 3.1 Pro (High)", "Claude Sonnet 4.6 (Thinking)") are
GONE from the list, so
validate_model rejects them — verified live on 1.1.5: the old label raised
"unknown agy model ... expected one of: <slugs>" without spending a call, while
the slug form round-tripped clean. Note that agy's settings.json `"model"` field
is NOT that same surface: on this 1.1.25 install it holds the human label
`Gemini 3.8 Flash (High)` and agy honors it (that is the default the no-`model`
call above resolved through). Only `--model` requires a slug, so don't read a
label in that file as a stale config. Nothing in the bridge's
machinery had to change (validation was always format-agnostic, which is exactly
why the whole suite stayed green through this break) — but every docstring and
README example that named an old label was actively steering callers into a
failed first call, so all of them now name slugs. Note the slug bakes the
reasoning effort in for the models that expose variants, which is why there are
three flash entries and no separate effort argument here; 1.1.5 also added an
`--effort low|medium|high` session flag as a second axis, which this bridge does
NOT pass — the slug already pins the combination we want.

Compat (re-verified on agy 1.0.15): state-file paths, last_conversations.json
(still keyed by workspace path), and the transcript schema are unchanged, and a
normally-completing -p run still writes the JSONL transcript this bridge reads —
re-confirmed with a live round-trip. NEW in 1.0.15: `agy -p` also writes the
clean answer to stdout on Windows (the print-mode non-TTY-output fix), so the
bridge now prefers stdout and uses the transcript only as a fallback; the
transcript path stays fully exercised on older agy, non-Windows, and --sandbox
runs. (The other 1.0.15 changes don't touch this bridge: the "MCP connection
timeout → 60 s" is agy acting as an MCP *client* connecting to custom servers —
the opposite direction from this bridge — and the rest are interactive-TUI /
paste-shortcut / permissions-panel fixes.) (Nothing in agy 1.0.13 or 1.0.14 touches
this bridge either: their changes are interactive-TUI / plugin / skill /
browser-task fixes plus permission-rule tweaks — strict-by-default "Always
Approve" matching, a regex: opt-in, relaxed redirection checks — and
permissions still do NOT gate -p. 1.0.14's "MCP configuration path mismatch"
fix concerns agy loading custom MCP servers as a CLIENT, the opposite direction
from this bridge, which drives agy via its CLI. 1.0.13's removed "Resume in the
same project" exit-hint line doesn't matter: the bridge reads the transcript,
never agy's stdout, which it surfaces only on a non-zero exit.) (Nothing in agy
1.0.12 — interactive
--project/--new-project launch flags and the "default project regardless of active
workspace" resolution change, Esc-confirm in comment mode, OSC8 terminal hyperlinks,
reverse diff cycling (shift+n), ctrl+o scrollback fix, Makefile/LaTeX code-block
rendering, the AES-NI/DPI-firewall TLS fix, or the backtab/pgdown key-string
fixes — touches the paths, schema, or the print-mode TTY-leak this bridge depends
on. The new permission-config precedence — per-project files under
~/.gemini/config/projects/ now outrank ~/.gemini/antigravity-cli/settings.json —
is config the bridge never reads; the "model" field still lives in settings.json,
and permissions still do NOT gate -p, so the SECURITY note below stands. The bridge
also never passes --project, relying on cwd=workspace + conversation pinning.) agy
now ALSO dual-writes every
conversation to a SQLite store at ~/.gemini/antigravity-cli/conversations/<id>.db;
the 1.0.4
changelog says SQLite "will be the CLI's conversation format", so JSONL is on its
way out. _read_response handles this: it reads the JSONL transcript when present
and falls back to the SQLite store (_read_response_db) when it isn't — already the
case for --sandbox runs — so the bridge keeps working once JSONL goes away. The
1.0.5 -p metadata fix also stopped agy from writing metadata to the cwd, so
last_conversations.json now updates reliably under cache/.

Execution modes (agy 1.1.0): 1.1.0 added an agent execution-mode system — a
`--mode` launch flag (accept-edits | plan) plus a new interactive default,
request-review, that PAUSES before file writes to show a diff preview. This does
NOT affect the bridge. `-p` is spawned with DEVNULL stdin, and the request-review
approval gate only engages on an INTERACTIVE stdin: given EOF-on-stdin, print mode
still auto-executes every tool call with no prompt (re-verified on 1.1.0 — a
file-writing task completed and wrote its file in ~36 s, exit 0, identically with
and without `--mode accept-edits`). So the bridge kept NOT passing `--mode`; the
`request-review` toolPermission agy has logged since 1.0.5 stays a no-op for -p.
SUPERSEDED IN PART by 1.1.12, which fixed `--mode` being ignored in headless -p
entirely — which is why that 1.1.0 test could not have shown anything else. The
bridge now passes `--mode plan` when a caller opts in, and only then; see the
plan-mode paragraph at the end of the SECURITY note. `accept-edits` stays
unpassed, since --dangerously-skip-permissions already auto-approves everything.
Full compat re-verified on 1.1.0 via the bridge itself: ask + conversation-pinned
continue round-trips return clean over stdout, and base dir /
last_conversations.json / JSONL-primary transcript are all intact (SQLite
dual-write present — 260 .db — but JSONL still written).

Headless permissions (agy 1.1.3) — the one change that DID break this bridge, and
why we now pass --dangerously-skip-permissions. Everything above about print mode
auto-executing tools was true through 1.1.2. 1.1.3 closed exactly that gap: a tool
needing a permission confirmation is no longer auto-approved headlessly, it is
SOFT-DENIED (print mode has no way to prompt), and agy names the allow-rule on
stderr. Verified on 1.1.3: without the flag even a plain "read pyproject.toml and
report the version" is denied — agy exits 0 having done nothing, stdout empty,
stderr "a tool required the \"command\" permission ... so it was auto-denied". That
makes every tool-using bridge call dead, so _agy_base_args now passes
--dangerously-skip-permissions on all six agy argv paths (ask/continue, watch,
image, and the four swarm workers). Verified with the flag: file writes, terminal
commands and workspace reads all run again, exit 0 with the clean answer on stdout
(a bridge round-trip against this repo returned the correct pyproject version).
ORDER MATTERS — see _agy_base_args: `-p` takes the prompt as its VALUE, so the flag
must precede it or it BECOMES the prompt. Note the 1.1.3 gate is NOT a usable
safety knob for this bridge, for the same reason as --sandbox: it denies read-only
file reads and cannot prompt, so "gated" here means a sub-agent that can do
nothing — hence no opt-out knob. That exit-0-with-no-answer shape is also why
_run_agy now folds agy's stderr into the error when the transcript scrape comes up
empty; otherwise agy's actionable notice never reaches the caller.

1.1.4 walked back part of that gate, and it does NOT affect us. Its note reads
"headless (-p) runs now honor persisted settings.json policies, including
permissions, file access, sandbox mode, auto-execution, and artifact review" —
i.e. -p stopped being a blanket soft-deny and instead follows whatever the user's
settings.json says. That would matter if we relied on the default, but
--dangerously-skip-permissions still wins over those persisted policies, so the
flag stays load-bearing and stays exactly where it is. Re-verified live on 1.1.4
against a workspace deliberately ABSENT from settings.json trustedWorkspaces and
with a permissions.allow list naming neither file nor command access: a workspace
file read returned the right contents, and a terminal command and a file write
both executed. Two consequences worth keeping in mind: the flag is now the only
thing standing between a bridge call and the user's own settings.json policy, and
a user who removed it hoping for a safety gate would get whatever their
settings.json happens to say rather than the 1.1.3 deny-everything — neither
changes this module's posture, which already assumes arbitrary code execution.

Rest of 1.1.1–1.1.4 reviewed: nothing else breaks the bridge, and several changes
help it. Benign-and-beneficial: 1.1.1 made `-p` return a non-zero exit + stderr on
a server-side failure (was a silent empty success) and stopped `-p` reading stdin
when the prompt comes from a flag (we already pass DEVNULL, so belt-and-suspenders
against the subprocess hang); 1.1.2 makes a truly headless run with no auth
fail-fast instead of blocking; 1.1.3 fixed conversations breaking after certain
tool calls (corrupted history that blocked all further responses) — a win for the
continue/transcript path; 1.1.4 stopped `/btw` side-questions leaking into the
conversation list as duplicates carrying the PARENT's title, which is the list
_read_last_conv_id picks from, so one way to resume the wrong conversation is now
gone (we never issue /btw ourselves, but the user's interactive sessions share
that store). Not-us: the 1.1.2/1.1.3 "MCP servers hanging / schema
paths / leaked subprocesses" fixes are agy acting as an MCP *client* toward custom
servers — the opposite direction from this bridge, which drives agy's CLI. The rest
(1.1.3 `/codesearch`, no-flickering copy-on-select, compaction markers, startup /
render / keybinding fixes; 1.1.1 artifact-viewer search, nested-subagent display,
`--project` default rename; 1.1.4 stacked leading slash commands, `/diff` scroll
jitter, a custom Enter binding, and clearer eligibility errors) is interactive-TUI
and never on the `-p` path. 1.1.4's `subagent: false` fix (agents declaring it were
still invocable as subagents) rides along on `--agent`, which this bridge does not
pass — it stays on agy's default agent. One
security-tightening note, not a break: 1.1.3 stopped auto-approving out-of-workspace
writes in always-proceed mode; the module's SECURITY posture stays deliberately
conservative regardless (assume arbitrary code), so no claim is loosened on it.

Structured print-mode output (agy 1.1.8) — the first agy change that lets this
bridge DELETE guesswork rather than work around a break, and the reason the
transcript/SQLite scraping described above is now a FALLBACK rather than the primary
read path. 1.1.8 gave `-p` an `--output-format` flag (text | json | stream-json)
plus `--json-schema`. Nothing
broke — re-verified live on 1.1.8 that the pre-existing text path still round-trips
(ask, conversation-pinned continue, and `--model` all returned clean) — but the
`json` format is strictly better than parsing bare text, so _run_agy now asks for
it whenever supports_json_output() says the installed agy is 1.1.8+. Verified live,
the result is one object: {conversation_id, status, response, duration_seconds,
num_turns, usage{...,cache_read_tokens}}, and it composes with every flag this
bridge passes (`--conversation` continue returned num_turns=2 with memory intact,
`--model` round-tripped, `--dangerously-skip-permissions` unaffected).

Two things that buys us. (1) `response` is a contractual field, replacing the
"we verified stdout carries only the answer" assumption the text path rests on.
(2) `conversation_id` is agy telling us EXACTLY which conversation the run used —
previously the bridge could only infer that from last_conversations.json (shared
state agy rewrites for every session, including the user's own interactive TUI work
in the same folder) or from brain-dir mtimes. _run_agy now records that id per
workspace and _build_agy_args prefers it when pinning a continue, falling back to
last_conversations.json and then `-c`. Consequence worth knowing: on 1.1.8+ an
antigravity_continue resumes THIS BRIDGE's last thread in that workspace, where
before it could land on a conversation the user had started interactively in the
same folder since. That is what the pinning was always trying to do; it can only
now be done exactly. The map is process-local, so a restarted server simply falls
back to the old resolution order.

WATCH mode now rides the same 1.1.8 API, via `stream-json` (see _StreamWatch).
Instead of polling the undocumented JSONL transcript on a timer and inferring which
brain dir belongs to this run, the watched runners consume agy's typed NDJSON event
stream — `init` / `step_update` / `result` — straight off stdout. The premise was
verified before writing any of it: the events arrive INCREMENTALLY (a 17 s run
spread 18 events over 12.4 s), and a live watched run through the bridge grew its
step count 0 → 3 → 6 → 7 while agy worked. What the stream gives that the scrape
could not: the real `tool_info.parameters.CommandLine` as a nested object (the
transcript stores tool args JSON-encoded inside a string, which is why
_clean_tool_arg exists), `text_delta` fragments per agent_response step, explicit
ACTIVE→DONE transitions, and `conversation_id` — so a WATCHED run now records its
conversation for later pinning exactly like the plain path, closing an asymmetry
that used to leave watch depending on last_conversations.json. The answer comes
from the terminal `result` event, which is the SAME field the plain path reads, so
watch=True and watch=False can no longer disagree about what the answer is.

Two things still read the transcript on purpose. Continue-mode history seeding
(_read_agy_history) shows PRIOR turns in the viewer, and stream-json describes only
the current run — it is cosmetic and already degrades to [] when unreadable. And
every stream path keeps _resolve_and_read as a fallback for a run that produces no
`result` event (agy died mid-stream, or ignored the flag). Pre-1.1.8 agy keeps the
whole original _WatchFeed path, re-verified live by forcing supports_json_output()
off against a real agy: no --output-format in argv, transcript scrape, right answer.

`--json-schema` remains unadopted: it works (verified — it adds a validated
`structured_output` object alongside the prose `response`) but no bridge tool
currently needs a caller-supplied schema.

ANSWER SHAPE — a deliberate, user-visible change. agy's `response` is the whole
turn: every agent_response step concatenated. The old transcript scrape returned
only the LAST completed PLANNER_RESPONSE. On a single-step ask they are identical
(verified: '0.21.4' both ways), but on a chatty multi-step run they differ — measured
on one run, 297 chars ("I will first count the .py files.\nNext, I will print today's
date.\n…\nCompleted counting .py files (19 found)…") versus 128 for the last step
alone, with the json answer ENDING IN the transcript answer. The full turn is what
the bridge now returns, on every path. Rationale: `result.response` is agy's own
contract for "what this turn produced", and this release's whole direction is to
trust that contract instead of the bridge's reconstruction of it — the last-step
rule was never a product decision, just the best a transcript scrape could do, and
it silently DROPS content whenever the model does its real work and then closes with
a short "Done." The cost is narration noise on multi-step runs; the watch window
exists to show that narration, but dropping content is not recoverable.

Why the version gate rather than "just pass the flag": on 1.1.8 an unrecognised
--output-format VALUE is silently ignored and agy prints plain text (verified —
`--output-format bogus` exited 0 with a normal answer), but a pre-1.1.8 agy has no
such FLAG at all and could fail arg parsing on every call. supports_json_output()
therefore checks the version and answers False when it can't be parsed, and
_parse_json_result returns None on anything that isn't the expected object so a
silently-ignored flag degrades to the text path instead of crashing.

Rest of 1.1.7 reviewed, nothing else touches this bridge: the `-p` fix for sending
a prompt before the account-eligibility check finished is a benign win on our exact
path; the disabled-plugins-still-running-hooks fix, the MCP OAuth relaxation
(Salesforce/Atlassian — agy as an MCP *client*, the opposite direction from this
bridge), the `/btw` first-action crash, and the Windows CJK clipboard-copy fix are
all interactive-TUI or client-side. Same for the rest of 1.1.8: `copyOnSelect` is a
TUI setting, and the compound-command allow-always improvement is an interactive
permission-prompt change (print mode still bypasses that via
--dangerously-skip-permissions).

Machine-readable `agy models` (agy 1.1.11) — the second agy change that DID break
this bridge, and it broke the `model` argument outright rather than degrading it.
1.1.11/1.1.12 made the `models` and `agents` subcommands machine-readable, and their
lines went from a bare slug to a TAB-SEPARATED `<slug>\t<human label>` record (the
change is in no changelog entry; the canary test was green on 1.1.10, issue #3
reports the break on 1.1.11, and it was reproduced here on 1.1.12). The bridge
read each whole line as a slug, so validate_model then rejected EVERY valid model
with an error that listed the very slug it had just refused ("unknown agy model
'gemini-3.6-flash-high'; expected one of: gemini-3.6-flash-high<TAB>Gemini 3.6 Flash
(High), …") — reproduced end-to-end through antigravity_ask before the fix.
_parse_models_output now keeps the first tab field, which reads both formats. Two
notes for the next reader: 1.1.12's changelog advertises `--output-format json` for
these subcommands but the shipped binary has no such flag (`agy models
--output-format json` exits 1 with "flags provided but not defined: -output-format";
`agy models --help` lists only -h/--help), so TSV is the only machine-readable form
there is; and the "Fetching available models..." progress line now goes to stderr,
leaving stdout as the list and nothing else. The rest of the model story is
unchanged: the live slug list is the same eleven entries as on 1.1.6, and
`--model` IS honored in print mode again — 1.1.10 fixed the flags being applied
after model configuration had initialized, which had made `-p --model` silently
fall back to the persisted default. Verified on 1.1.12 the cheap way, without
spending a call: `agy --model gemini-3.1-pro-high -p "/model"` answers
gemini-3.1-pro-high, where a bare `-p "/model"` answers the settings.json default.

Free quota reads (agy 1.1.11/1.1.12) — the first agy change that lets this bridge
ADD a capability for nothing. Print mode now answers read-only slash commands
itself, with no agent turn, no quota spend, and no conversation left behind:
1.1.11 added /usage, /quota, /credits, /model, /effort, /skills, and 1.1.12 added
/permissions, /hooks, /help, /config, /changelog. antigravity_status now runs
`agy -p "/usage"` and reports the remaining share per model family (Gemini vs
Claude-and-GPT, weekly and five-hour), flagging a family at 0% as a problem — the
tool already promised to tell you what will go wrong before you spend a call, and
"you are out of quota" is the most common such answer. supports_print_usage() gates
it at 1.1.11 as a SAFETY gate, not a feature probe: below that the same argv is a
prompt, so a diagnostic advertised as free would quietly spend a call. Note the
probe deliberately omits --disable-slash-commands, the one bridge call that wants
agy's slash handling; see _read_agy_usage.

That same slash handling is why the shield stays. 1.1.11 replaced the silent
fall-through for interactive-only commands with an explicit refusal, so the old
hazard (a prompt starting with "/schedule …" actually running it) is now agy's own
error rather than an action — and that error recommends exactly the flag this
bridge already passes ("pass --disable-slash-commands to send /clear to the model
as literal text", exit 2, verified on 1.1.12). The read-only set is the reason the
shield is still load-bearing: unshielded, an innocent prompt opening with "/model"
or "/usage" gets agy's table instead of an answer. Re-verified end-to-end on 1.1.12
through this bridge — antigravity_ask("/clear Reply with the single word BRIDGE…")
returned BRIDGE.

`--effort` stays unadopted, now with a harder reason than "the slug already pins
it": it is not a universal axis. `agy --model claude-sonnet-4-6 --effort low` exits
with "invalid model selection … --effort is not supported for model
'claude-sonnet-4-6'", so exposing it as a bridge argument would need per-model
validation to avoid handing callers a flag that fails on half the menu, while
buying nothing for the gemini slugs that already bake the level in. (1.1.10 fixed
`--effort` being ignored in `-p`, and a bare `--effort` resolving against the
default model instead of the selected one; both are moot while we don't pass it.)

Rest of 1.1.11/1.1.12 reviewed, nothing else breaks the bridge and several changes
help it. Checked because it looked risky and turned out benign: 1.1.12 stopped
swallowing startup diagnostics into the log file and now surfaces them, including
the `--conversation` not-found warning that the continue path can trigger — they go
to STDERR, so stdout stays a pure JSON result object (verified with a deliberately
bogus `--conversation`: exit 0, clean JSON on stdout, `warning: conversation "…"
not found` on stderr, and agy silently starts a new conversation). Benign wins:
1.1.12 fixed a Windows crash resolving the conversation transcript path in the
trajectory log converter (the artifact the watch path's log_uri points at), made
headless `-p` settle a choice itself where it would otherwise stall on a question
nobody is there to answer (fewer bridge timeouts), raised the per-session
tool-declaration limit (heavier MCP setups), and 1.1.11 made retries honor the
server-supplied delay and stopped an empty credits response reading as a zero
balance ("Out of credits" errors that were not real). Not-us: Vim editing mode,
artifact-viewer wrapping/outline/callouts, terminal hyperlinks, plugin enablement
in config.json, and the tool-call-header summaries are interactive-TUI; 1.1.11's
allowlist fixes (an entry tokenizing to zero command words matching everything;
auto-approval while in request-review mode) are real security fixes on the
permission path that `-p` bypasses anyway via --dangerously-skip-permissions, and
1.1.11's admin-controls and MCP-progress-callback fixes are agy acting as an MCP
*client*, the opposite direction from this bridge.

SECURITY — read this: `agy -p` runs the model as an autonomous agent that
executes its tools (read/write files, run shell commands, reach the network)
with no approval gate. Through 1.1.2 that was unconditional and had NO opt-out:
re-verified empirically on agy 1.0.9 / Windows that print mode ran
out-of-workspace writes even WITHOUT --dangerously-skip-permissions, a no-op for
-p at the time, and agy 1.0.5's permission system (its logs show
toolPermission=request-review) never gated print-mode execution either. agy 1.1.3
added a real headless gate at last — but it soft-denies so broadly (plain file
reads included) that a gated -p can do no useful work, so this bridge opts out of
it with --dangerously-skip-permissions (see the headless-permissions note above).
The flag is load-bearing now rather than decorative, and what it restores is
exactly the posture this note has always described: assume every call runs
arbitrary code with your privileges.

--sandbox is NOT a usable safety knob for this bridge. agy 1.0.6 fixed
--sandbox flag propagation into -p (its 1.0.6 changelog calls this "sandbox
isolation correctly enforced"), and verified here it now DOES block terminal/
shell command execution in print mode. But that "isolation" is partial and
misleadingly named: re-verified on 1.0.9 that under --sandbox the model still
wrote a file OUTSIDE its workspace via the write_to_file tool — so --sandbox
does NOT constrain filesystem writes or network egress, only the terminal.
(agy 1.0.9 hardened the sandbox's command path — stricter exact-match command
checks, .git added to its dangerous-paths list — but none of that closes the
out-of-workspace write_to_file hole.) Worse for us, a --sandbox run that hits
a blocked terminal command writes NO JSONL transcript (only the SQLite .db, as
re-confirmed on 1.0.9), so the bridge would fail to read a response.
Re-verified on 1.1.0: nothing here changed. A sandboxed terminal command still
gets blocked and stalls print mode (it returned "Error: timeout waiting for
response", exit 1, having executed nothing), while write_to_file still runs under
--sandbox and still lands OUTSIDE the declared workspace (exit 0). The new 1.1.0
`--mode accept-edits` and `--sandbox` coexist without error, but neither makes -p
safe. For both reasons the bridge deliberately does NOT pass --sandbox. Of agy's own
knobs, 1.1.3's headless permission gate is the closest thing to safe-and-useful,
and it lands on the useless side of that line (see the headless-permissions note
above).

--mode plan (agy 1.1.12+) IS the exception, and it is opt-in per call rather than
part of the posture above. Verified on 1.1.20 through this bridge, with a control
that makes the claim falsifiable: the same prompt -- run `cmd /c echo SHELLRAN >
<absolute path>` -- EXECUTED and created the file on a normal call, and created
nothing at all under plan=True, which answered with a plan document written into
agy's own brain dir instead. A file read still answered normally, so unlike
--sandbox and unlike the 1.1.3 gate this restricts without disabling. It also
survives --dangerously-skip-permissions, which the bridge keeps passing (dropping
it would soft-deny the very reads plan mode exists to allow).

Do not oversell it. Plan mode constrains agy's AGENT LOOP, so it is enforced the
way Copilot's and Cursor's modes are and not the way codex's seatbelt/landlock
sandbox is: it is a strong default for "look at this repo but don't touch it", not
a boundary to put in front of a hostile prompt. For that, use codex_ask with
sandbox="read-only". And it costs the slash shield: agy refuses the combination
with --disable-slash-commands, printing "--mode plan has no effect while slash
command expansion is disabled" and then running UNRESTRICTED -- the exact
looks-restricted-but-isn't outcome plan mode exists to prevent -- so the bridge
drops that flag and enforces the equivalent client-side in
_guard_plan_mode_prompt.

So `workspace` is only a starting context, NOT a security boundary:
every call effectively runs arbitrary code with your privileges. Only invoke
this bridge with trusted prompts on trusted content (untrusted input here is
the classic prompt-injection "lethal trifecta"). For real isolation, run the
whole bridge inside a container or VM.
"""

import asyncio
import atexit
import json
import logging
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Optional, Union

from fastmcp import Context, FastMCP

import proc_tree
import stats

# Server-level instructions: the routing guide. An MCP client may send these to its
# model on connect, so a host model learns how and WHEN to reach for these tools
# without anyone opening the README. Not every host does (measured 2026-11, 0.36):
#   - Claude Code 2.1.319 cuts instructions AND each tool description at 4,096 chars
#     (older versions at 2,048);
#   - Copilot forwards them only with --allow-all-mcp-server-instructions;
#   - the agy CLI forwards neither instructions nor descriptions up front.
# So the text is ORDERED for truncation: the offer trigger, a one-line picker and
# the workspace rule come first and stand on their own within ~1,900 chars; per-
# backend detail, mechanics, the status/version relay and watch follow, and
# Security is last. The largest variant (every backend on) stays <= 3,800 chars,
# which a test pins. What a host never shows is covered twice more: every tool
# description repeats the workspace rule and its own routing sentence, and
# `agent-intern rules` prints this exact text for a host's own rules file.
#
# The text is assembled from the backends AGENT_INTERN_BACKENDS turns on (see
# _parse_backends), so it never routes the model to a tool the server dropped.

# Every backend, in the order the instructions list them.
BACKENDS = (
    "antigravity",
    "codex",
    "copilot",
    "cursor",
    "claude",
    "grok",
    "opencode",
    "kimi",
    "muse",
)

# The backends agent_swarm can dispatch to: all but Kimi.
_SWARM_BACKENDS = frozenset(BACKENDS) - {"kimi"}

_EXPERIMENTAL_BACKENDS = frozenset({"grok", "kimi", "muse"})

# How the opening sentence names each backend.
_BACKEND_TITLES = {
    "antigravity": "Antigravity (Gemini)",
    "codex": "OpenAI Codex",
    "copilot": "GitHub Copilot",
    "cursor": "Cursor",
    "claude": "Claude Code",
    "grok": "Grok Build (xAI, EXPERIMENTAL)",
    "opencode": "opencode (any model, incl. FREE ones)",
    "kimi": "Kimi Code (Moonshot, EXPERIMENTAL)",
    "muse": "Muse Code (Meta, EXPERIMENTAL)",
}

# Each backend's clause in the one-line picker near the top.
_BACKEND_PICKS = {
    "antigravity": "antigravity_* for fast, cheap calls and images",
    "codex": "codex_* for the hardest reasoning and a real OS sandbox",
    "copilot": "copilot_* on a Copilot plan",
    "cursor": "cursor_* on a Cursor plan (GPT/Claude/Grok models)",
    "claude": "claude_* for large refactors and careful reviews",
    "grok": "grok_* on a SuperGrok plan",
    "opencode": "opencode_* when the user has no subscription (free models)",
    "kimi": "kimi_* on a Kimi plan",
    "muse": "muse_* on a Muse plan",
}

# Each backend's detail line under "Backends".
_BACKEND_GUIDES = {
    "antigravity": """\
- antigravity_* (Gemini) — the only image model; no real sandbox.""",
    "codex": """\
- codex_* (OpenAI) — a REAL OS sandbox: read-only by default, \
sandbox="workspace-write" to let it edit.""",
    "copilot": """\
- copilot_* (GitHub) — best-effort sandbox, not an OS boundary.""",
    "cursor": """\
- cursor_* (Cursor) — wide model menu via `model`; agent-enforced sandbox \
(read-only = ask mode).""",
    "claude": """\
- claude_* (Claude Code) — agent-enforced sandbox; workspace-write edits files \
but runs no shell.""",
    "grok": """\
- grok_* (Grok Build, EXPERIMENTAL, community-verified on Windows) — needs \
SuperGrok or XAI_API_KEY; OS sandbox works on Linux/macOS only (workspace-write \
edits cancel on Windows).""",
    "opencode": """\
- opencode_* (opencode) — free `opencode/*` models need no account and answer in \
seconds; add a key for Claude/GPT-class models. Agent-enforced sandbox.""",
    "kimi": """\
- kimi_* (Kimi Code, EXPERIMENTAL, never live-verified) — NO sandbox; needs \
`kimi login` or an API key.""",
    "muse": """\
- muse_* (Muse Code, EXPERIMENTAL, real model unverified) — needs a Muse plan or \
META_API_KEY; read-only switches its write/shell/web tools off.""",
}


def _parse_backends(raw: Optional[str]) -> tuple[tuple[str, ...], list[str]]:
    """The backends AGENT_INTERN_BACKENDS turns on, and the names in it that match none.

    `raw` is a comma- or space-separated list of BACKENDS names, in any case.
    Unset or blank turns every backend on. So does a list in which no name
    matches, since a server with no backend has nothing to offer; the caller warns
    about the unknown names either way.
    """
    if not raw or not raw.strip():
        return BACKENDS, []
    names = [n.lower() for n in re.split(r"[,\s]+", raw.strip()) if n]
    unknown = [n for n in names if n not in BACKENDS]
    enabled = tuple(b for b in BACKENDS if b in names)
    return (enabled or BACKENDS), unknown


def _server_instructions(enabled: tuple[str, ...]) -> str:
    """The routing guide, covering only the `enabled` backends and their tools.

    Ordered for hosts that truncate it: see the note above BACKENDS."""
    titles = [_BACKEND_TITLES[b] for b in enabled]
    named = titles[0] if len(titles) == 1 else ", ".join(titles[:-1]) + " and " + titles[-1]
    gains = "spends that quota instead of your tokens"
    if "antigravity" in enabled:
        gains += ", gets a second model-family opinion, and can generate images"
    else:
        gains += " and gets a second model-family opinion"
    intro = (
        f"This server runs {named} as sub-agents on the USER'S OWN quota. Delegating here {gains}."
    )

    triggers = []
    if "antigravity" in enabled:
        triggers.append("- an IMAGE: antigravity_image (antigravity_image_swarm for several).")
    if _SWARM_BACKENDS.intersection(enabled):
        triggers.append(
            "- many independent sub-tasks: agent_swarm runs them in parallel, mixing "
            "backends.\n"
            "- something to JUDGE, RESEARCH or ATTACK with several models: preset_swarm "
            "(jury, research, red-team, council; swarm_presets lists them)."
        )
    triggers.append(
        "- bulk, mechanical work (a rename across 30 files, boilerplate, a first-pass "
        "port).\n"
        "- a heavier or different-family second opinion on a risky diff or design call."
    )

    picks = "; ".join(_BACKEND_PICKS[b] for b in enabled)
    guides = [_BACKEND_GUIDES[b] for b in enabled]
    if _EXPERIMENTAL_BACKENDS.intersection(enabled):
        guides.append(
            "Run an EXPERIMENTAL backend's *_status first, and tell the user plainly "
            "if it fails rather than retrying."
        )

    return f"""\
{intro}

{_INSTRUCTIONS_OFFER}
{chr(10).join(triggers)}
{_INSTRUCTIONS_DONT}

Pick: {picks}.

{_INSTRUCTIONS_WORKSPACE}

Backends:
{chr(10).join(guides)}

{_INSTRUCTIONS_MECHANICS}"""


_INSTRUCTIONS_OFFER = """\
OFFER IT — don't wait to be asked. When a task fits one of these, say so in ONE \
line before you start (backend and reason) and ask. Ask once per task; if the user \
declines, drop it for that task. Delegate without asking only for images, or where \
the user already said to:"""

_INSTRUCTIONS_DONT = """\
Don't offer for a couple of tool calls, for work that leans on context only this \
conversation has, or when the ~10-30 s round trip costs more than doing it."""

_INSTRUCTIONS_WORKSPACE = """\
ALWAYS pass workspace=<the project dir>. It defaults to the server's cwd, so \
without it the sub-agent sees no repo: the most common mistake."""

_INSTRUCTIONS_MECHANICS = """\
Mechanics:
- *_continue resumes the thread rooted at that workspace; swarm workers are \
one-shot.
- *_status spends no quota: run it when a call says "not found". Its `bridge \
version` row says when a newer agent-intern release is out; if so, tell the user \
in one line, with the upgrade command it names. Nobody else will.
- watch=true opens a live browser view of the agent (same return value).

Security: every backend is an autonomous agent, and only a real OS sandbox is a \
hard boundary. Use trusted prompts on trusted content only."""


def _claude_hidden_in_claude_code(
    enabled: tuple[str, ...], raw: Optional[str], env=None
) -> tuple[tuple[str, ...], bool]:
    """(`enabled` minus claude, True) when this server's host is Claude Code.

    Claude Code sets CLAUDECODE=1 for the processes it starts, this server included,
    and a claude backend there is the host delegating to itself: the same quota,
    spent twice. So it is left out unless AGENT_INTERN_BACKENDS names claude
    explicitly, which always wins. `raw` is AGENT_INTERN_BACKENDS as read."""
    env = os.environ if env is None else env
    if env.get("CLAUDECODE") != "1" or "claude" not in enabled:
        return enabled, False
    named = {n.lower() for n in re.split(r"[,\s]+", (raw or "").strip()) if n}
    if "claude" in named:
        return enabled, False
    rest = tuple(b for b in enabled if b != "claude")
    return (rest or enabled), bool(rest)


CLAUDE_HIDDEN_NOTE = (
    "claude is off because the host is Claude Code (CLAUDECODE=1); to turn it on "
    "anyway, name claude in AGENT_INTERN_BACKENDS"
)

# Read once at import, like AGY_BIN below; the launching process's environment wins.
ENABLED_BACKENDS, _UNKNOWN_BACKENDS = _parse_backends(os.environ.get("AGENT_INTERN_BACKENDS"))
ENABLED_BACKENDS, CLAUDE_HIDDEN = _claude_hidden_in_claude_code(
    ENABLED_BACKENDS, os.environ.get("AGENT_INTERN_BACKENDS")
)

SERVER_INSTRUCTIONS = _server_instructions(ENABLED_BACKENDS)

# The running bridge's version — the source of truth is THIS file (not the
# installed package metadata, which goes stale on editable installs). Keep in
# sync with pyproject.toml's version. Compared at startup against the latest
# tag on GitHub so a long-lived clone learns when to `git pull`.
__version__ = "0.43.0"

# Passed explicitly: without it the MCP handshake's serverInfo.version reports
# fastmcp's own version, not the bridge's.
mcp = FastMCP("agent-intern", instructions=SERVER_INSTRUCTIONS, version=__version__)

# Logs go to stderr (stdout is the MCP protocol channel). Quiet by default;
# set AGY_BRIDGE_DEBUG=1 for per-call diagnostics. See _configure_logging.
log = logging.getLogger("agy_bridge")

# The agy executable to invoke. Defaults to "agy" (resolved via PATH); set the
# AGY_BIN env var to an explicit path when agy isn't reliably on PATH — e.g. on
# Windows where a new terminal/reboot can drop it:
#   AGY_BIN=%LOCALAPPDATA%\agy\bin\agy.exe
# Read once at import; the launching process's environment wins.
AGY_BIN = os.environ.get("AGY_BIN", "agy")

# The update check asks PyPI which release is newest: that is what `uvx agent-intern@latest`
# installs, so it cannot announce a tag whose upload has not finished (or failed). It is the
# only network call the server makes on its own; set AGENT_INTERN_NO_UPDATE_CHECK=1 to skip
# it. A fork that is not on PyPI sets AGY_BRIDGE_REPO to its own GitHub repo instead, and
# the check then reads that repo's tags. GITHUB_REPO also names where the release notes live.
PYPI_JSON_URL = "https://pypi.org/pypi/agent-intern/json"
_FORK_REPO = os.environ.get("AGY_BRIDGE_REPO") or None
GITHUB_REPO = _FORK_REPO or "SinanTufekci/agent-intern"
# The Claude Code plugin pins the server to its own release (plugin/.mcp.json), so
# `uvx agent-intern@latest` cannot move it; a plugin update does. Named in the update
# notice next to the uvx command, for that one install path only.
PLUGIN_UPDATE_CMD = "claude plugin update agent-intern@agent-intern"

AGY_DATA = Path.home() / ".gemini" / "antigravity-cli"
LAST_CONVERSATIONS = AGY_DATA / "cache" / "last_conversations.json"
BRAIN_DIR = AGY_DATA / "brain"
CONVERSATIONS_DIR = AGY_DATA / "conversations"  # agy 1.0.4+ SQLite store
# agy saves generated images here when not given an explicit absolute save path
SCRATCH_DIR = AGY_DATA / "scratch"

# Serializes agy invocations within this process. Concurrent runs would race
# on last_conversations.json (agy rewrites it on every call), so a second
# request could pick up the first request's conversation id.
_AGY_LOCK = threading.Lock()

# Latest agy version the bridge's state-file assumptions were verified against.
# Newer agy releases may change paths/schemas (the SQLite migration is the known
# risk), so we warn at startup if the installed agy is newer than this.
#
# 1.6.4 re-verification (live, Windows, 2026-12-24): sixteen releases from 1.5.20 and a
# minor bump, no break. On agy's own default (gemini-4-neon-high, also what `/model`
# picks in a clean HOME): a watched ask whose stream-json tool steps still carry
# step_index and ACTIVE/DONE, a continue in the same conversation, a turn cut by a 5 s
# --print-timeout (the "nothing came back" error), an image, and a two-worker watched
# swarm in isolated HOMEs. plan=True on the base name `gemini-4-neon` answered, wrote
# its plan to the brain dir and left the worktree alone. An unknown --conversation id
# still exits 1 before a model call, and `/usage` still parses. The DRIFT is the catalog
# again, in no changelog entry: gemini-helium (low..xhigh) is in; gemini-4-argon,
# gemini-3.8-flash, gemini-pro-orchestrator-argon and gpt-oss-120b are out; the human
# labels lost their "4" ("Gemini Neon (High)"). Helium and the orchestrators were NOT
# called. 1.6.1's read_file dropped its line-number prefixes, which only the model
# sees. Not re-checked: `schema`, an image swarm, a host load in either host.
#
# 1.5.20 re-verification (live, Windows, 2026-11-30, issue #14): twelve releases from
# 1.5.8, one behaviour change and the catalog again. Through _run_agy on agy's own
# default (Gemini 4 Neon (High) here): ask, continue in the same conversation, a
# two-worker swarm, and a web-research turn cut by a 40 s --print-timeout, which
# came back exit 3 with an EMPTY `response` (the turn was still in tool calls), and
# whose conversation a continue then answered from. 1.5.20 made an unknown
# --conversation id exit 1 with `conversation "<id>" not found` before any model call,
# where older agy started a new conversation (see _lost_conversation_error; both
# runners checked live). In a clean HOME, `/model` shows agy's default moved onto
# Gemini 4 Neon (High). `agy models` adds gemini-4-neon (low..xhigh) and
# gemini-4-carbon (low..high) and renames the orchestrators: gemini-pro-orchestrator
# is "Orchestrator (Carbon)", -neon and -argon are new, -g1-pro is gone. The
# orchestrator slugs were NOT called. Since 1.5.10 a turn also waits out rate limits
# of up to 4 minutes and silent high-effort thinking of up to 10 minutes, which a
# caller sees only as a longer call. Not re-checked on 1.5.20: watch mode against a
# real turn, an image, plan mode with a tool call, `schema`.
#
# 1.5.8 re-verification (live, Windows, 2026-11-13): five releases from 1.5.3, no
# break. Ask and continue in the same conversation on gemini-3.8-flash-high, a
# watched ask (the viewer state carried the model), `--model gemini-4-hydrogen`
# (base name) and `--model gemini-4-hydrogen-high`, and a two-worker read-only swarm
# on gemini-4-hydrogen-high all answered. The DRIFT is the catalog: a
# gemini-4-hydrogen family (low, medium, high, xhigh) and
# gemini-pro-orchestrator-g1-pro ("Orchestrator (Argon)") are new in `agy models`;
# the 1.5.8 changelog lists Hydrogen only for API-key / ADC / gateway sign-ins, yet
# an AI Pro login lists and answers it. The orchestrator slug was NOT called.
# 1.5.7 made headless `-p` start in Auto agent mode (it held with
# --dangerously-skip-permissions). Not re-checked on 1.5.8: an image, plan mode
# with a tool call, `schema`, the default model in a clean HOME (this machine's
# settings.json pins Gemini 4 Argon (High)). Host loads held: a fresh Claude Code
# session (29 tools) and a fresh agy session (32), each answering an ask.
#
# 1.5.3 re-verification (live, Windows, 2026-11-09, feat/0.36): ask, continue, an
# image, a two-worker swarm and a cut-short turn (the 1.5.0 exit-3 timeout) held;
# nothing in 1.5.2/1.5.3 touches the bridge's path. The model list, the default
# model and base names were NOT re-checked on 1.5.3 (see the 1.5.1 note).
#
# 1.5.1 re-verification (live, Windows, 2026-11-05, this branch): two releases and
# one REAL change. Ask, continue in the same conversation, an image, a two-worker
# swarm, `agy models` (the same 13 suffixed slugs), `/usage` and `/model` held, and
# an antigravity_ask through this server hosted by agy itself answered. 1.5.0 made
# an expired --print-timeout EXIT 3 (status ERROR, finished_reason print_timeout,
# an AGY_ERROR DEADLINE_EXCEEDED line plus the old stderr mark), where 1.2.0-1.4.x
# exited 0; every runner here raised "agy exited 3" before its timeout check ran.
# The check now comes first (see _run_agy), verified live with a 6 s timeout. agy
# also accepts an effort-less base name (`--model gemini-4-argon`), which
# validate_model now does too. Not re-checked: watch mode, image swarm, plan mode,
# schema.
#
# 1.4.12 re-verification (live, Windows): fourteen releases and a minor bump, no
# break. Ask on the default model, continue in the same conversation, an image, a
# two-worker swarm, `--model gemini-4-argon-high`, `/usage` and `/changelog` (both
# still answered by the CLI, no conversation left behind) all held. 1.4.7 stopped
# headless runs from "rendering the transcript for display", but the JSONL
# transcript is still written: the swarm workers, which read nothing else, answered.
# 1.4.11 added `finished_reason` to the json and stream-json results (see
# _FINISHED_EARLY_REASONS); an expired --print-timeout reports "print_timeout" and
# still exits 0 with status SUCCESS and the same stderr line, so the old check held
# and the field is a second signal. Only print_timeout was seen live; "error" and
# "interrupted" are handled as the changelog describes them. The drift is the model
# catalog once more: a gemini-4-argon family (low, medium, high), in no changelog
# entry until 1.4.3 fixed it for GEMINI_API_KEY users, and agy's own default moved
# onto it: in a clean HOME with no settings.json, 1.4.12 picked Gemini 4 Argon
# (Medium). `/usage` gained a matching "Gemini 4 Argon" family whose limit is named
# "Gemini 4 Argon Weekly Limit" (no "Remaining"), which the parser already handled.
#
# 1.3.5 re-verification (live, Windows): thirteen releases and a minor bump, no
# break. Ask on the default model, continue pinning the same conversation, a
# one-worker swarm, and `/usage` all held. 1.3.2 stopped
# --dangerously-skip-permissions from approving the plan in /plan mode, which
# looked like it could leave `--mode plan` waiting for a review that never comes;
# it doesn't: plan=True answered in 58 s, wrote its plan to the brain dir and left
# the worktree untouched. 1.2.14 made `--json-schema` refuse a root other than
# "type": "object", with exit 1 and a one-line stderr before any model call, so
# _normalize_json_schema still only demands an object and lets agy name the rule.
# The only drift is the model catalog again (see the model-slug note above).
# `--model claude-sonnet-5-5-high` passed validate_model and reached agy, which
# answered with the account's exhausted Claude quota, so that family's answer path
# is unverified; the slug itself is not.
#
# 1.2.10 re-verification (live, Windows): eleven releases and a minor bump, and one
# REAL break. 1.2.0 made an expired --print-timeout return its partial output with
# exit 0 and status SUCCESS, so every runner here was handing back truncated
# answers as whole ones — reproduced through _run_agy before the fix (5629 chars
# ending "when an artisan", returned as the answer). _print_timeout_error restores
# the old contract; verified after the fix on _run_agy, _run_agy_watched and an
# isolated swarm worker. Everything else held: ask on the default model and on
# `--model gemini-3.8-flash-low`, continue pinning the same conversation, the json
# result object, the JSONL transcript read, `agy models` <slug>\t<label> with an
# unchanged catalog, and the `/usage` table. 1.2.6's AGY_ERROR stderr line and
# 1.2.10's exit 3 for a turn that dies on a model error need nothing: both are
# non-zero exits, which already raise with the stderr tail attached.
#
# 1.1.25 re-verification (live, Windows): ask round-tripped through _run_agy with
# the real argv on both the default-model path and `--model gemini-3.8-flash-high`,
# the `--output-format json` object still carries conversation_id/status/response,
# `agy models` still emits <slug>\t<label>, the `/usage` quota table still parses
# (antigravity_status reported both families at 100% without spending a call), and
# the JSONL transcript read path still resolves. The ONLY drift in 1.1.21-1.1.25 is
# the model catalog -- 3.8 in, 3.5 out -- which is data, not plumbing, and is
# handled where it belongs (see the model-slug note above and
# DOCUMENTED_AGY_MODELS).
#
# Two upstream fixes in this range landed directly on shapes this bridge relies on,
# and both moved TOWARD it. 1.1.23 fixed subcommands such as `models` hanging on an
# inherited, unclosed stdin -- exactly the hang list_agy_models has always spawned
# with stdin=DEVNULL to dodge, so that workaround is now belt-and-braces rather
# than load-bearing (it stays: the bridge still supports older agy). And 1.1.24
# fixed headless runs with piped stdout/stderr hanging on EXIT, by setting
# FD_CLOEXEC so a grandchild process can no longer hold the caller's pipes open;
# every call here is `capture_output=True`, so that was a live timeout risk on the
# bridge's own argv shape, absorbed until now only by the subprocess timeout.
#
# Watch out for one false alarm this range introduces: agy left an EMPTY brain dir
# behind (no transcript, just empty .user_uploaded/ and scratch/) at the moment it
# self-updated, and antigravity_status dutifully reported "newest transcript [!!]"
# for it. The read path was fine -- the very next bridge call wrote a real
# transcript and status went green -- so an empty newest-conversation is a stale
# artifact, not a regression. (Issue #8: the row now skips such conversations, and
# ones still running or whose turn failed; see _transcript_status_row.)
VERIFIED_AGY_VERSION = (1, 6, 4)

# First agy version whose print mode understands `--output-format json` (1.1.8).
# Below this the flag is unknown to agy's parser, so the bridge must not pass it
# and stays on the plain-text stdout path. See supports_json_output.
JSON_OUTPUT_MIN_VERSION = (1, 1, 8)

# First agy version whose print mode EXPANDS slash commands and skills instead of
# sending them to the model as literal text (1.1.9), and whose parser therefore
# understands the `--disable-slash-commands` opt-out. See
# supports_disable_slash_commands and _agy_base_args.
SLASH_COMMANDS_MIN_VERSION = (1, 1, 9)

# First agy version that answers read-only slash commands in print mode itself,
# without an agent turn, quota spend, or a conversation left behind (1.1.11 added
# /usage, /quota, /credits, /model, /effort, /skills; 1.1.12 added /permissions,
# /hooks, /help, /config, /changelog). This is what makes the quota rows in
# antigravity_status free. See supports_print_usage.
USAGE_PRINT_MIN_VERSION = (1, 1, 11)

# First agy version that HONORS `--mode` in headless print mode (1.1.12). The flag
# parses on older builds and does nothing there -- 1.1.12's changelog says it
# plainly: "--mode being ignored in headless -p runs, where a valid value such as
# accept-edits or plan was never applied and an unrecognized value produced no
# warning at all." That is why plan mode is GATED rather than best-effort. Every
# other gate here degrades to a lesser-but-safe path when it answers False; this
# one cannot, because plan mode is a RESTRICTION. Silently dropping it would hand
# back a fully-empowered run to a caller who asked for a look-but-don't-touch one,
# reporting success either way. See supports_plan_mode.
PLAN_MODE_MIN_VERSION = (1, 1, 12)

# Poll window for the transcript/conversation-id to appear after agy exits.
# agy has already returned 0 by the time we read, so the common case resolves
# on the first attempt; the poll just absorbs filesystem-flush lag.
_RESPONSE_POLL_DEADLINE_S = 5.0
_RESPONSE_POLL_INTERVAL_S = 0.1

# How often the streaming runner re-reads the transcript to emit progress while
# agy is still working. agy flushes the transcript in coarse chunks (verified on
# 1.0.9: it can stay empty for ~15 s then append several entries at once), so
# progress is deliberately coarse — a handful of ticks per run, not token-level.
_PROGRESS_POLL_INTERVAL_S = 0.4

# How often to emit an MCP progress notification while a blocking agy run is in
# flight (see _run_with_progress). agy reports no real percentage, so progress is
# a coarse time bar (elapsed / timeout); ~1 s keeps clients' bars moving without
# spamming notifications.
_PROGRESS_NOTIFY_INTERVAL_S = 1.0


def _parse_agy_version(text: str) -> Optional[tuple[int, int, int]]:
    """Extract a (major, minor, patch) tuple from `agy --version` output."""
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", text)
    if not m:
        return None
    return (int(m.group(1)), int(m.group(2)), int(m.group(3)))


def _compat_warning(version: Optional[tuple[int, int, int]]) -> Optional[str]:
    """Return a warning if the installed agy is newer than we've verified.

    None if the version is unknown, equal to, or older than VERIFIED_AGY_VERSION.
    """
    if version is None or version <= VERIFIED_AGY_VERSION:
        return None
    detected = ".".join(map(str, version))
    verified = ".".join(map(str, VERIFIED_AGY_VERSION))
    return (
        f"agy {detected} is newer than the {verified} this bridge was verified "
        "against. If responses look wrong or empty, agy may have changed its "
        "state-file layout (the SQLite conversation format is the known risk). "
        "Pin a known-good agy version if needed."
    )


def _env_truthy(name: str) -> bool:
    """True if env var `name` is set to a truthy value (1/true/yes/on)."""
    return os.environ.get(name, "").strip().lower() in {"1", "true", "yes", "on"}


def _debug_enabled() -> bool:
    """True if AGY_BRIDGE_DEBUG is set to a truthy value (1/true/yes/on)."""
    return _env_truthy("AGY_BRIDGE_DEBUG")


def _update_check_disabled() -> bool:
    """True if the update check is switched off. AGENT_INTERN_NO_UPDATE_CHECK is the
    name; AGY_BRIDGE_NO_UPDATE_CHECK, what it was called before, still works."""
    return _env_truthy("AGENT_INTERN_NO_UPDATE_CHECK") or _env_truthy("AGY_BRIDGE_NO_UPDATE_CHECK")


def _http_json(url: str):
    """GET `url` and decode the JSON body, or None on ANY failure (offline, DNS,
    rate limit, HTTP error, bad JSON): the update check must never block or raise."""
    req = urllib.request.Request(
        url,
        headers={"Accept": "application/json", "User-Agent": "agent-intern-bridge"},
    )
    try:
        with urllib.request.urlopen(req, timeout=4) as resp:
            return json.load(resp)
    except (urllib.error.URLError, OSError, ValueError, TimeoutError):
        return None


def _latest_on_pypi() -> Optional[tuple[int, int, int]]:
    """The newest release PyPI serves for agent-intern (its `info.version`, which
    PyPI keeps free of pre-releases and yanked files), or None."""
    body = _http_json(PYPI_JSON_URL)
    if not isinstance(body, dict):
        return None
    info = body.get("info")
    version = info.get("version") if isinstance(info, dict) else None
    return _parse_agy_version(version) if isinstance(version, str) else None


def _latest_github_tag() -> Optional[tuple[int, int, int]]:
    """The highest semver tag on GITHUB_REPO (a fork that is not on PyPI), or None."""
    tags = _http_json(f"https://api.github.com/repos/{GITHUB_REPO}/tags?per_page=100")
    if not isinstance(tags, list):  # e.g. a {"message": "rate limit"} error body
        return None
    versions = [
        v
        for v in (_parse_agy_version(t.get("name", "")) for t in tags if isinstance(t, dict))
        if v is not None
    ]
    return max(versions) if versions else None


# How long a lookup is remembered. A server process lives as long as its host session and
# every *_status call asks, so without this each one would pay a network round trip (and
# GitHub's tag list allows an address 60 anonymous calls an hour). A miss is remembered
# briefly so being offline does not cost a 4 s timeout on every call either.
_LATEST_TTL_S = 6 * 60 * 60
_LATEST_MISS_TTL_S = 10 * 60
_latest_cache: Optional[tuple[float, Optional[tuple[int, int, int]]]] = None
_latest_lock = threading.Lock()


def _fetch_latest_release_version() -> Optional[tuple[int, int, int]]:
    """Best-effort: the newest published agent-intern release, or None.

    PyPI by default, the fork's GitHub tags when AGY_BRIDGE_REPO is set. Cached for
    _LATEST_TTL_S (a failed lookup for _LATEST_MISS_TTL_S). ANY failure returns None.
    """
    global _latest_cache
    with _latest_lock:
        now = time.monotonic()
        if _latest_cache is not None:
            fetched_at, value = _latest_cache
            if now - fetched_at < (_LATEST_TTL_S if value is not None else _LATEST_MISS_TTL_S):
                return value
        value = _latest_github_tag() if _FORK_REPO else _latest_on_pypi()
        _latest_cache = (time.monotonic(), value)
        return value


def _release_notes_url(version: tuple[int, int, int]) -> str:
    """Where the notes for `version` are: its GitHub release."""
    return f"https://github.com/{GITHUB_REPO}/releases/tag/v{'.'.join(map(str, version))}"


def _update_warning(latest: Optional[tuple[int, int, int]]) -> Optional[str]:
    """Return a warning if `latest` is a newer bridge version than this file.

    None if no newer release is known, or if either version can't be parsed.

    Names the uvx upgrade FIRST and the source one second, because that is the
    order the install paths actually rank: the README recommends `uvx
    agent-intern` from PyPI, and this message used to say only "git pull in the
    repo" -- advice with no repo to run it in for the recommended install, and
    advice that disagreed with the upgrade line _bridge_version_status prints in
    chat. Two update notices in one codebase should not hand out different
    commands, and the wrong one should not be the one aimed at most users.
    """
    current = _parse_agy_version(__version__)
    if latest is None or current is None or latest <= current:
        return None
    newest = ".".join(map(str, latest))
    return (
        f"A newer Agent Intern bridge is available: v{newest} "
        f"(you are running v{__version__}). What changed: {_release_notes_url(latest)} . "
        "Upgrade with `uvx agent-intern@latest --version` (or change the pinned version, "
        "or `git pull` if you installed from source; Claude Code plugin users: "
        f"`{PLUGIN_UPDATE_CMD}`), then restart your MCP host. "
        "Set AGENT_INTERN_NO_UPDATE_CHECK=1 to silence this."
    )


# Text decoding for every CLI subprocess. The backends emit UTF-8, but bare
# text=True decodes with the LOCALE codepage (locale.getpreferredencoding) — cp1254
# on a Turkish Windows, cp1252 elsewhere — which silently mangles every non-ASCII
# answer: "dosyası" came back as "dosyasÄ±" through antigravity_ask, exactly
# 'dosyası'.encode('utf-8').decode('cp1254'). Decode UTF-8 explicitly and never
# raise on a stray byte. Mirrors cursor_bridge._TEXT, which already got this right.
_TEXT = {"encoding": "utf-8", "errors": "replace"}


def _spawn_kwargs(name: str = "") -> dict:
    """Extra subprocess kwargs that detach agy from the host's controlling terminal.

    Historically (agy ≤1.0.14) `agy -p` wrote its progress/answer to the
    controlling terminal (TTY/console) directly, NOT to its stdout file
    descriptor — which was both why capturing stdout yielded nothing AND why,
    under an interactive terminal, agy's text leaked into the host (e.g. straight
    into Claude Code's TUI prompt input). agy 1.0.15 fixed this on Windows: `-p`
    now writes the clean answer to stdout in a non-TTY subprocess (so _run_agy
    prefers stdout there). Detaching is kept anyway as belt-and-suspenders: it
    still prevents the terminal leak on older agy and on platforms the 1.0.15 fix
    may not cover, and never hurts the stdout path. Windows: CREATE_NO_WINDOW.
    POSIX: a new session (no controlling tty).

    `name` overrides the platform (defaults to os.name) so both branches stay
    unit-testable without globally mutating os.name — which would break pathlib
    (and pytest's own bookkeeping) on non-Windows hosts.
    """
    if (name or os.name) == "nt":
        # CREATE_NO_WINDOW is Windows-only; the literal fallback lets the "nt"
        # branch be exercised on any OS (the value is only ever used on Windows).
        return {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)}
    return {"start_new_session": True}


def _drain_pipe(stream) -> "tuple[threading.Thread, list]":
    """Continuously read a child's PIPE into a buffer on a daemon thread.

    The watch-mode runners loop on proc.poll() while pumping the transcript, but do
    NOT read the child's stdout/stderr during that loop. On agy 1.0.15+ `agy -p`
    writes its full final answer to stdout; a large answer (or verbose stderr) can
    fill the fixed OS pipe buffer, block agy's write, and hang it forever — the loop
    then runs to the hard deadline and reports a FALSE timeout with a truncated
    transcript answer. Draining each pipe on its own thread keeps the buffer empty so
    the child never blocks (the same thing subprocess.run/communicate does for the
    non-watched paths). Join the thread after the process exits; "".join(chunks) is
    the full captured output.
    """
    chunks: list = []

    def _reader():
        try:
            for line in stream:
                chunks.append(line)
        except (ValueError, OSError):
            pass  # pipe closed (e.g. by proc.kill()) — stop quietly
        finally:
            try:
                stream.close()
            except OSError:
                pass

    t = threading.Thread(target=_reader, daemon=True)
    t.start()
    return t, chunks


def _pump_pipe(stream, on_line) -> "tuple[threading.Thread, list]":
    """_drain_pipe, but hand each line to `on_line` as it arrives.

    This is how the watched runners consume agy's stream-json stdout: the events
    must be processed WHILE agy works, but the run loop still has to stay free to
    enforce its hard deadline (a blocking read on stdout could never time out). So
    the parsing happens here on the reader thread and the loop keeps polling.
    Draining is still the other half of the job — an unread pipe fills its OS buffer
    and hangs the child (see _drain_pipe).

    `on_line` must not raise; exceptions are swallowed so a parse bug can never kill
    the reader thread and re-introduce the pipe-buffer hang it exists to prevent.
    """
    chunks: list = []

    def _reader():
        try:
            for line in stream:
                chunks.append(line)
                try:
                    on_line(line)
                except Exception:  # noqa: BLE001 - a bad line must not stop the drain
                    log.debug("stream handler failed on a line", exc_info=True)
        except (ValueError, OSError):
            pass  # pipe closed (e.g. by proc.kill()) — stop quietly
        finally:
            try:
                stream.close()
            except OSError:
                pass

    t = threading.Thread(target=_reader, daemon=True)
    t.start()
    return t, chunks


def _get_agy_version() -> Optional[str]:
    """Return `agy --version` output, or None if agy can't be run."""
    try:
        proc = proc_tree.run_captured(
            [AGY_BIN, "--version"],
            starts_agent=False,  # a probe, not an agent run
            stdin=subprocess.DEVNULL,
            **_TEXT,
            timeout=15,
            **_spawn_kwargs(),
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return (proc.stdout or "") + (proc.stderr or "")


def _startup_checks() -> None:
    """Warn (once, at startup) about a stale agy or a newer bridge release.

    Both checks are best-effort and non-fatal: the agy check runs `agy --version`
    locally; the update check asks PyPI (skipped via AGENT_INTERN_NO_UPDATE_CHECK,
    silent on any network failure).
    """
    if _UNKNOWN_BACKENDS:
        log.warning(_backends_status()[2])
    default_row = _agy_default_status()
    if default_row and not default_row[1]:
        log.warning(default_row[2])
    agy_warning = _compat_warning(_parse_agy_version(_get_agy_version() or ""))
    if agy_warning:
        log.warning(agy_warning)
    if not _update_check_disabled():
        update_warning = _update_warning(_fetch_latest_release_version())
        if update_warning:
            log.warning(update_warning)


def _configure_logging() -> None:
    """Route bridge logs to stderr; DEBUG when AGY_BRIDGE_DEBUG is set."""
    handler = logging.StreamHandler()  # defaults to stderr
    handler.setFormatter(logging.Formatter("[agy-bridge] %(levelname)s: %(message)s"))
    log.handlers[:] = [handler]
    log.setLevel(logging.DEBUG if _debug_enabled() else logging.WARNING)
    log.propagate = False


def _normalize_workspace(ws: Optional[str]) -> str:
    return proc_tree.resolve_workspace(ws)


def _read_last_conv_id(workspace: str) -> Optional[str]:
    if not LAST_CONVERSATIONS.exists():
        return None
    try:
        data = json.loads(LAST_CONVERSATIONS.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if workspace in data:
        return data[workspace]
    for k, v in data.items():
        if k.lower() == workspace.lower():
            return v
    return None


def _find_newest_conv_after(start_time: float) -> Optional[str]:
    if not BRAIN_DIR.exists():
        return None
    best = None
    best_mtime = start_time - 2
    for child in BRAIN_DIR.iterdir():
        if not child.is_dir():
            continue
        try:
            mtime = child.stat().st_mtime
        except OSError:
            continue
        if mtime > best_mtime:
            best = child.name
            best_mtime = mtime
    return best


# --- minimal protobuf wire reader, for agy's SQLite `steps.step_payload` blobs ---
# agy 1.0.4 added a SQLite conversation store and the changelog says it "will be
# the CLI's conversation format". When agy stops writing the JSONL transcript the
# bridge falls back to reading the .db (see _read_response_db). The schema is
# undocumented; these helpers walk the protobuf wire format well enough to pull
# the final answer — verified against the JSONL transcript across 114 local
# conversations (104 byte-identical, 10 a longer superset, 0 wrong).
def _pb_varint(buf: bytes, i: int):
    shift = val = 0
    while True:
        b = buf[i]
        i += 1
        val |= (b & 0x7F) << shift
        if not b & 0x80:
            return val, i
        shift += 7


def _pb_fields(buf: bytes) -> list:
    """(field_number, wire_type, value) for each field in a protobuf message.
    value is raw bytes for length-delimited fields and the int for varints; other
    wire types are skipped. Best-effort — stops on malformed input, never raises."""
    out: list = []
    i, n = 0, len(buf)
    while i < n:
        try:
            tag, i = _pb_varint(buf, i)
            field, wt = tag >> 3, tag & 7
            if wt == 0:
                v, i = _pb_varint(buf, i)
                out.append((field, 0, v))
            elif wt == 2:
                ln, i = _pb_varint(buf, i)
                out.append((field, 2, buf[i : i + ln]))
                i += ln
            elif wt == 5:
                i += 4
            elif wt == 1:
                i += 8
            else:
                break
        except IndexError:
            break
    return out


def _pb_bytes(fields: list, num: int) -> list:
    """The length-delimited values of field `num` (bytes / string / sub-message)."""
    return [v for f, wt, v in fields if f == num and wt == 2]


# step_type / status codes in the SQLite `steps` table, reverse-engineered to
# mirror the JSONL transcript's type=PLANNER_RESPONSE / status=DONE filter.
_DB_PLANNER_RESPONSE = 15
_DB_STATUS_DONE = 3


def _read_response_db(conv_id: str) -> Optional[str]:
    """Final planner answer from agy's SQLite store (`conversations/<id>.db`).

    Mirrors _read_response's JSONL logic — the last completed planner-response
    step's text — read from the `steps` table (step_payload protobuf: the
    sub-message at field 20, its string at field 1). Returns None if the .db is
    missing/unreadable or has no such step, so the caller can fall through to a
    clear error. Best-effort: agy's schema is undocumented and may change."""
    db_path = CONVERSATIONS_DIR / f"{conv_id}.db"
    if not db_path.exists():
        return None
    try:
        con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        try:
            rows = con.execute(
                "SELECT step_payload FROM steps WHERE step_type=? AND status=? ORDER BY idx",
                (_DB_PLANNER_RESPONSE, _DB_STATUS_DONE),
            ).fetchall()
        finally:
            con.close()
    except sqlite3.Error:
        return None
    answer: Optional[str] = None
    for (payload,) in rows:
        if not payload:
            continue
        for sub in _pb_bytes(_pb_fields(payload), 20):
            for text in _pb_bytes(_pb_fields(sub), 1):
                try:
                    decoded = text.decode("utf-8")
                except UnicodeDecodeError:
                    continue
                if decoded.strip():
                    answer = decoded
    return answer


def _read_response(conv_id: str) -> str:
    """Final model answer for a conversation: the last completed planner response.

    Reads agy's JSONL transcript (the fast path) and falls back to its SQLite
    conversation store when the JSONL is missing or empty. That fallback matters
    today (a --sandbox run writes no JSONL, only the .db) and is the migration agy
    has announced — so the bridge keeps working once JSONL goes away entirely."""
    transcript = BRAIN_DIR / conv_id / ".system_generated" / "logs" / "transcript.jsonl"
    chunks: list[str] = []
    if transcript.exists():
        for line in transcript.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue
            if (
                entry.get("source") == "MODEL"
                and entry.get("status") == "DONE"
                and entry.get("type") == "PLANNER_RESPONSE"
                and (entry.get("content") or "").strip()
            ):
                chunks.append(entry["content"])
    if chunks:
        # Last completed planner response is the final answer (tool steps come earlier).
        return chunks[-1]

    # JSONL absent or empty — fall back to the SQLite (.db) store.
    db_answer = _read_response_db(conv_id)
    if db_answer is not None:
        return db_answer

    db_path = CONVERSATIONS_DIR / f"{conv_id}.db"
    if not transcript.exists():
        raise RuntimeError(
            f"No transcript for conversation {conv_id}: neither the JSONL ({transcript}) "
            f"nor a readable SQLite store ({db_path}) yielded a completed planner response. "
            "If you upgraded agy, its conversation format may have changed in a way the "
            "bridge can't yet parse."
        )
    raise RuntimeError(
        f"No completed MODEL response in transcript {transcript} (and no usable SQLite "
        f"fallback at {db_path}). agy may have failed silently or timed out."
    )


def _transcript_entries(conv_id: str) -> list[dict]:
    """All parsed JSONL entries for a conversation, or [] if no transcript yet.

    Unlike _read_response this is non-raising and returns every entry (not just
    the final answer) — it's the live feed the streaming runner polls for
    progress. Re-reads the whole file each call; transcripts are small (a handful
    of entries per turn), so that's cheap enough for the poll loop.
    """
    transcript = BRAIN_DIR / conv_id / ".system_generated" / "logs" / "transcript.jsonl"
    if not transcript.exists():
        return []
    out: list[dict] = []
    for line in transcript.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def _strip_user_request(text: str) -> str:
    """Unwrap agy's <USER_REQUEST>…</USER_REQUEST> envelope around a stored prompt.

    agy records each user turn's content wrapped in a <USER_REQUEST> tag (sometimes
    with only the opening tag). The watch history should show the clean prompt, so
    peel the wrapper; falls back to the raw text if no wrapper is present.
    """
    t = (text or "").strip()
    m = re.search(r"<USER_REQUEST>\s*(.*?)\s*</USER_REQUEST>", t, re.DOTALL)
    if m:
        return m.group(1).strip()
    if t.startswith("<USER_REQUEST>"):
        return t[len("<USER_REQUEST>") :].strip()
    return t


def _read_agy_history(conv_id: str) -> list[dict]:
    """Prior turns of an agy conversation for the watch view: [{role, content}, …].

    Oldest first. Walks the JSONL transcript in order: each USER_INPUT (unwrapped
    from its <USER_REQUEST> envelope) is a user turn, and the LAST completed
    PLANNER_RESPONSE before the next user input is that turn's assistant answer
    (earlier planner steps within a turn are tool-call narration, not the answer).
    Best-effort — returns [] if the transcript is missing/unreadable. Note: agy may
    store a truncated `content` for very long older turns (its own transcript cap),
    so those answers can come back clipped.
    """
    turns: list[dict] = []
    pending: Optional[str] = None
    for e in _transcript_entries(conv_id):
        src, typ = e.get("source"), e.get("type")
        if src == "USER_EXPLICIT" and typ == "USER_INPUT" and e.get("content"):
            if pending is not None:
                turns.append({"role": "assistant", "content": pending})
                pending = None
            turns.append({"role": "user", "content": _strip_user_request(e["content"])})
        elif (
            src == "MODEL"
            and typ == "PLANNER_RESPONSE"
            and e.get("status") == "DONE"
            and (e.get("content") or "").strip()
        ):
            pending = e["content"].strip()  # keep the latest; it's the turn's final answer
    if pending is not None:
        turns.append({"role": "assistant", "content": pending})
    return turns


def _clean_tool_arg(value) -> str:
    """Unwrap a tool-call arg. agy stores them JSON-encoded (a quoted/escaped
    string inside the string), so one json.loads turns e.g. CommandLine into the
    real command. Falls back to the raw value if it isn't double-encoded."""
    if not isinstance(value, str):
        return "" if value is None else str(value)
    try:
        decoded = json.loads(value)
        if isinstance(decoded, str):
            return decoded.strip()
    except (json.JSONDecodeError, ValueError):
        pass
    return value.strip()


def _entry_to_watch_lines(entry: dict, cwd: str = "") -> list[tuple[str, str]]:
    """Richer per-entry breakdown for the watch window: the model's narration,
    the ACTUAL command it runs (from tool_calls), and a command-finished marker.
    A tool that runs no command shows its name and target, relative to `cwd`.

    Returns a list of (kind, text) where kind is 'narration' | 'command' |
    'result'; the viewer maps kind to colour/symbol. A single planner step can
    yield two lines (its narration + the actual command it runs).
    """
    if entry.get("source") != "MODEL":
        return []
    etype = entry.get("type")
    lines: list[tuple[str, str]] = []
    if etype == "PLANNER_RESPONSE":
        content = (entry.get("content") or "").strip()  # can be a bare newline (agy 1.6.4)
        if content:
            lines.append(("narration", content.splitlines()[0][:200]))
        for call in entry.get("tool_calls") or []:
            args = (call or {}).get("args") or {}
            name = (call or {}).get("name") or ""
            if name == "invoke_subagent":
                lines.append(("narration", _subagent_line([_clean_tool_arg(args.get("Role"))])))
                continue
            cmd = _clean_tool_arg(args.get("CommandLine"))
            if not cmd:
                cmd = _clean_tool_arg(args.get("toolSummary") or args.get("toolAction"))
            if not cmd:  # agy 1.6.4 stores neither, only the tool's own arguments
                cmd = _tool_line(name, {k: _clean_tool_arg(v) for k, v in args.items()}, cwd)
            if cmd:
                lines.append(("command", cmd[:200]))
    elif etype == "RUN_COMMAND" or (
        # What every finished tool is called on agy 1.6.4; starting a sub-agent is no command.
        etype == "GENERIC" and "Created the following subagent" not in (entry.get("content") or "")
    ):
        failed = entry.get("exit_code") not in (None, 0)
        lines.append(
            ("result", f"exit code {entry['exit_code']}" if failed else "command finished")
        )
    return lines


# Canonical extension per detected image format. Drives extension-correction:
# agy's image model picks the format itself (JPEG for photos, PNG for flat
# graphics), regardless of the requested filename's extension.
_IMAGE_EXT = {"JPEG": ".jpg", "PNG": ".png", "GIF": ".gif", "WEBP": ".webp"}


def _detect_image_format(path: str) -> Optional[str]:
    """Sniff an image format from a file's magic bytes, or None if not an image."""
    try:
        with open(path, "rb") as f:
            head = f.read(16)
    except OSError:
        return None
    if head[:3] == b"\xff\xd8\xff":
        return "JPEG"
    if head[:8] == b"\x89PNG\r\n\x1a\n":
        return "PNG"
    if head[:4] == b"GIF8":
        return "GIF"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "WEBP"
    return None


def _canonical_ext(fmt: str) -> str:
    """Canonical file extension (with dot) for a detected image format."""
    return _IMAGE_EXT[fmt]


def _with_ext(path: str, ext: str) -> str:
    """Return `path` with its extension replaced by `ext` (e.g. '.jpg')."""
    return os.path.splitext(path)[0] + ext


def _resolve_output_path(output_path: Optional[str], workspace: str) -> str:
    """Resolve the absolute target path for a generated image.

    Omitted -> a timestamped default under `workspace`; relative -> joined to
    `workspace`; absolute -> used as-is. A name that is already taken gets -1, -2, …
    (see _free_path), so agy never writes over an existing file. The extension may
    still be corrected after generation (agy picks JPEG or PNG itself, regardless of
    the name).
    """
    if not output_path:
        stamp = time.strftime("%Y%m%d-%H%M%S", time.gmtime())
        path = os.path.join(workspace, f"agy-image-{stamp}Z.png")
    elif os.path.isabs(output_path):
        path = os.path.abspath(output_path)
    else:
        path = os.path.abspath(os.path.join(workspace, output_path))
    return _free_path(path)


_IMAGE_SUFFIXES = frozenset({".png", ".jpg", ".jpeg", ".webp", ".gif"})


def _taken_key(path: str) -> str:
    """How `taken` compares names: an image name by its stem alone, since the
    extension is corrected to the real bytes only after generation (a.png can end
    up as a.jpg); any other name in full. The extension check ignores case on every
    OS: normcase lowercases only on Windows, and a.JPEG is an image on Linux too."""
    stem, ext = os.path.splitext(os.path.normcase(os.path.abspath(path)))
    return stem if ext.lower() in _IMAGE_SUFFIXES else stem + ext


def _free_path(path: str, taken: frozenset = frozenset()) -> str:
    """`path`, or `<stem>-1<ext>`, `<stem>-2<ext>`, … : the first name that is neither
    an existing file nor in `taken` (paths already promised to other images). An
    image name in `taken` blocks every image extension of its stem (see _taken_key),
    so a.png and a.jpg promised to two workers cannot both land on a.jpg."""
    taken_keys = {_taken_key(t) for t in taken}

    def free(p: str) -> bool:
        return not os.path.exists(p) and _taken_key(p) not in taken_keys

    if free(path):
        return path
    stem, ext = os.path.splitext(path)
    n = 1
    while not free(f"{stem}-{n}{ext}"):
        n += 1
    return f"{stem}-{n}{ext}"


def _inside(path: str, folder: str) -> bool:
    """True if `path` resolves to somewhere under `folder` (symlinks followed)."""
    try:
        p = os.path.normcase(os.path.realpath(path))
        f = os.path.normcase(os.path.realpath(folder))
        return os.path.commonpath([p, f]) == f
    except (OSError, ValueError):  # ValueError: different drives on Windows
        return False


def _newest_scratch_image_after(start: float, scratch_dir: Optional[Path] = None) -> Optional[str]:
    """Newest recognized image in agy's scratch dir, modified at/after `start`
    (with a ~2 s buffer to absorb filesystem timestamp lag).

    agy falls back to ~/.gemini/antigravity-cli/scratch/ when not given an
    explicit absolute save path. Returns an absolute path string, or None.
    `scratch_dir` defaults to the real HOME's; an isolated swarm worker passes its own.
    """
    scratch = SCRATCH_DIR if scratch_dir is None else scratch_dir
    if not scratch.exists():
        return None
    best: Optional[str] = None
    best_mtime = start - 2
    for child in scratch.iterdir():
        if not child.is_file():
            continue
        try:
            mtime = child.stat().st_mtime
        except OSError:
            continue
        if mtime > best_mtime and _detect_image_format(str(child)):
            best = str(child)
            best_mtime = mtime
    return best


def _wrap_image_prompt(prompt: str, target: str) -> str:
    """Wrap a user image prompt with an explicit save path + path-only reply.

    agy honours an explicit absolute path; without one it falls back to its own
    scratch dir. Asking it to reply with only the path gives a reliable hint for
    locating the file.
    """
    base = prompt.rstrip()
    sep = "" if base.endswith(".") else "."
    return (
        f"{base}{sep} Save the generated image to this exact absolute path: "
        f"{target} . After saving, reply with ONLY the absolute file path where "
        f"you actually saved the image, nothing else."
    )


def _made_since(path: str, start: float) -> bool:
    """True if `path` is a file modified at/after `start` (same ~2 s buffer as the
    scratch scan), i.e. something this run could have written."""
    try:
        return os.path.isfile(path) and os.path.getmtime(path) >= start - 2
    except OSError:
        return False


def _image_source(
    target: str, agy_text: Optional[str], start: float, scratch_dir: Path
) -> Optional[str]:
    """The file this run produced, or None. Tried in order:

    1. `target`, the path agy was told to save to, if written during this run;
    2. the path agy names on the first line of its reply, but only inside the scratch
       dir or the target's folder and only if written during this run. agy's reply is
       model output: without these checks a wrong or injected path would hand the
       bridge any image on the machine, which it would then take into the workspace;
    3. the newest image the scratch dir gained during this run.
    """
    if _made_since(target, start):
        return target
    if agy_text and agy_text.strip():
        # agy may add prose after the path; take the first non-empty line.
        said = agy_text.strip().splitlines()[0].strip().strip('"')
        if (
            said
            and os.path.isabs(said)
            and (_inside(said, str(scratch_dir)) or _inside(said, os.path.dirname(target)))
            and _made_since(said, start)
        ):
            return said
    return _newest_scratch_image_after(start, scratch_dir)


def _place_image(src: str, target: str, scratch_dir: Path) -> tuple[str, str, int]:
    """Put the image `src` at `target` with its extension corrected to the real
    bytes, without replacing any existing file; return (final_path, format, size).

    `src` is MOVED only when it is the target itself (the file agy was asked to write)
    or lives in agy's scratch dir. Anything else is COPIED, so a file that is not
    clearly agy's own scratch output is never taken from where it was. A final name
    that is already taken gets -1, -2, … (see _free_path); the returned path says
    where the image really is. Raises RuntimeError if `src` is not an image.
    """
    fmt = _detect_image_format(src)
    if fmt is None:
        raise RuntimeError(
            f"{src!r} is not a recognized image. agy may have refused "
            "the request or returned text instead of an image."
        )
    final_path = _with_ext(target, _canonical_ext(fmt))
    same = os.path.normcase(os.path.abspath(src)) == os.path.normcase(os.path.abspath(final_path))
    if not same:
        final_path = _free_path(final_path)
        os.makedirs(os.path.dirname(final_path) or ".", exist_ok=True)
        own = os.path.normcase(os.path.abspath(src)) == os.path.normcase(os.path.abspath(target))
        if own or _inside(src, str(scratch_dir)):
            shutil.move(src, final_path)
        else:
            shutil.copy2(src, final_path)
    return final_path, fmt, os.path.getsize(final_path)


def _finalize_image(target: str, agy_text: Optional[str], start: float) -> tuple[str, str, int]:
    """Locate the generated image (see _image_source), place it at `target` with its
    extension corrected to the real magic-byte format (see _place_image), and
    return path + format + size. The returned path never lies about its bytes, and
    may carry a -N suffix when the corrected name was already taken.

    Returns (final_path, format, size_bytes). Raises RuntimeError if no image
    file is found, or if the located file is not a recognized image.
    """
    src = _image_source(target, agy_text, start, SCRATCH_DIR)
    if src is None:
        raise RuntimeError(
            f"antigravity_image: no image file found. Looked at target {target!r} and "
            f"scratch dir {SCRATCH_DIR}."
        )
    try:
        return _place_image(src, target, SCRATCH_DIR)
    except RuntimeError as e:
        raise RuntimeError(f"antigravity_image: {e}") from e


def _bridge_version_status() -> tuple[str, bool, str]:
    """Status row for the bridge's own version and whether a newer release exists.

    Always reports ok=True — an available update is informational, not a fault, so
    it must not flip the overall status to PROBLEMS FOUND. Honors
    AGENT_INTERN_NO_UPDATE_CHECK and stays ok (just uninformative) when PyPI is
    unreachable. This is what surfaces the update notice in an MCP client's chat
    (the startup stderr warning only lands in the host's logs).
    """
    label = "bridge version"
    if _update_check_disabled():
        return (label, True, f"v{__version__} (update check disabled)")
    latest = _fetch_latest_release_version()
    if latest is None:
        return (label, True, f"v{__version__} (update check unavailable — offline?)")
    current = _parse_agy_version(__version__)
    if current is not None and latest > current:
        newest = ".".join(map(str, latest))
        return (
            label,
            True,
            f"v{__version__} -> v{newest} available; upgrade: uvx agent-intern@latest --version "
            f"(Claude Code plugin: {PLUGIN_UPDATE_CMD}), then restart your MCP host "
            f"(what changed: {_release_notes_url(latest)})",
        )
    return (label, True, f"v{__version__} (latest)")


def _backends_status() -> tuple[str, bool, str]:
    """Status row for AGENT_INTERN_BACKENDS: which backends are on, and any name in
    it that matched none, which is the one thing that makes the row a problem."""
    off = [b for b in BACKENDS if b not in ENABLED_BACKENDS]
    detail = f"on: {', '.join(ENABLED_BACKENDS)}"
    if off:
        detail += f"; off: {', '.join(off)}"
    if os.environ.get("AGENT_INTERN_BACKENDS", "").strip():
        detail += " (AGENT_INTERN_BACKENDS)"
    if CLAUDE_HIDDEN:
        detail += f"; {CLAUDE_HIDDEN_NOTE}"
    if _UNKNOWN_BACKENDS:
        detail += (
            f"; ignored unknown name(s) {', '.join(map(repr, _UNKNOWN_BACKENDS))}"
            f" — valid: {', '.join(BACKENDS)}"
        )
    return ("backends", not _UNKNOWN_BACKENDS, detail)


def _bridge_status_rows() -> list[tuple[str, bool, str]]:
    """The rows every *_status opens with: the bridge's version, then, when
    AGENT_INTERN_BACKENDS turns a backend off or names an unknown one, the
    backends row."""
    rows = [_bridge_version_status()]
    if ENABLED_BACKENDS != BACKENDS or _UNKNOWN_BACKENDS:
        rows.append(_backends_status())
    depth = proc_tree.current_depth()
    if depth >= proc_tree.MAX_DEPTH:
        rows.append(
            (
                "nesting",
                False,
                f"delegation from here is refused: this server is {depth} agents deep "
                f"({proc_tree.DEPTH_ENV}={depth}, limit {proc_tree.MAX_DEPTH}); the checks "
                "below still run",
            )
        )
    return rows


# How many of the newest conversations _transcript_status_row tries before it calls
# the read path broken.
_TRANSCRIPT_PROBE_LIMIT = 10
# A conversation touched this recently may still be running (another bridge call, a
# swarm worker, agy's own UI), so failing to read it is no evidence of anything.
_TRANSCRIPT_IN_PROGRESS_S = 300.0


def _conversations_newest_first(limit: int) -> list[tuple[str, float]]:
    """(conversation id, brain-dir mtime) for the `limit` newest conversations."""
    if not BRAIN_DIR.is_dir():
        return []
    convs: list[tuple[str, float]] = []
    for child in BRAIN_DIR.iterdir():
        if not child.is_dir():
            continue
        try:
            convs.append((child.name, child.stat().st_mtime))
        except OSError:
            continue
    convs.sort(key=lambda c: c[1], reverse=True)
    return convs[:limit]


def _conversation_is_empty(conv_id: str) -> bool:
    """No transcript entries and no SQLite store: nothing was ever written to read.

    agy leaves such a brain dir behind when it self-updates (just empty
    .user_uploaded/ and scratch/ folders, seen on 1.1.24)."""
    return not _transcript_entries(conv_id) and not (CONVERSATIONS_DIR / f"{conv_id}.db").exists()


def _transcript_status_row() -> tuple[str, bool, str]:
    """Status row for the read path: can the bridge still read agy's answers?

    Issue #8: this used to read only the single newest conversation, and that one
    is often not finished. agy may have left it empty while self-updating, another
    bridge call or a swarm worker may be running it right now, or its turn may have
    failed (a quota error, a soft-denied tool) without writing an answer. Each of
    those flipped Overall to PROBLEMS FOUND while every call worked, and a calling
    agent then read that as "agy is broken".

    What the row is for is a change in agy's transcript format, and that breaks
    every conversation, not one. So: walk the newest _TRANSCRIPT_PROBE_LIMIT and
    report ok at the first readable answer. Fail only when none is readable and at
    least one of them is neither empty nor recent enough to still be running.
    """
    label = "newest transcript"
    convs = _conversations_newest_first(_TRANSCRIPT_PROBE_LIMIT)
    if not convs:
        return (label, True, "no conversations yet")
    now = time.time()
    skipped = 0
    suspect: Optional[str] = None
    for conv_id, mtime in convs:
        try:
            _read_response(conv_id)
        except RuntimeError as e:
            skipped += 1
            if (
                suspect is None
                and now - mtime > _TRANSCRIPT_IN_PROGRESS_S
                and not _conversation_is_empty(conv_id)
            ):
                suspect = str(e)
            continue
        if skipped:
            return (
                label,
                True,
                f"readable (skipped {skipped} newer without a finished answer: "
                "empty, still running or failed)",
            )
        return (label, True, "readable")
    if suspect is None:
        return (
            label,
            True,
            f"nothing finished to read yet (the {len(convs)} newest are empty or still running)",
        )
    return (label, False, f"none of the {len(convs)} newest is readable: {suspect}"[:160])


def _collect_status() -> list[tuple[str, bool, str]]:
    """Gather setup diagnostics as (label, ok, detail) rows.

    Spends no AI Pro quota: runs `agy --version`, asks agy for its own quota table
    (`-p "/usage"`, answered by the CLI without an agent turn on 1.1.11+ — see
    _quota_status_rows), inspects local state files, and (unless
    AGENT_INTERN_NO_UPDATE_CHECK is set) makes one best-effort PyPI call (remembered for
    hours) to report whether a newer bridge release exists.
    """
    return _bridge_status_rows() + _agy_status_rows()


def _agy_status_rows() -> list[tuple[str, bool, str]]:
    """agy's own rows of _collect_status, without the bridge rows every backend
    shares (`agent-intern doctor` prints those once, not per backend)."""
    rows: list[tuple[str, bool, str]] = []

    version = _parse_agy_version(_get_agy_version() or "")
    if version is None:
        rows.append(("agy CLI", False, "not found on PATH (or --version unparseable)"))
    else:
        vstr = ".".join(map(str, version))
        ok_compat = _compat_warning(version) is None
        detail = f"v{vstr} - " + ("compat OK" if ok_compat else "newer than verified")
        rows.append(("agy CLI", True, detail))
        rows.extend(_quota_status_rows())

    default_row = _agy_default_status()
    if default_row:
        rows.append(default_row)

    rows.append(("base dir", AGY_DATA.exists(), str(AGY_DATA)))

    if BRAIN_DIR.is_dir():
        n = sum(1 for c in BRAIN_DIR.iterdir() if c.is_dir())
        rows.append(("brain dir", True, f"{n} conversations"))
    else:
        rows.append(("brain dir", False, str(BRAIN_DIR)))

    rows.append(("last_conversations.json", LAST_CONVERSATIONS.exists(), str(LAST_CONVERSATIONS)))

    rows.append(_transcript_status_row())

    if CONVERSATIONS_DIR.exists():
        n = sum(1 for _ in CONVERSATIONS_DIR.glob("*.db"))
        rows.append(("SQLite store", True, f"present - {n} .db (JSONL still primary)"))
    else:
        rows.append(("SQLite store", True, "absent"))

    return rows


# Whether the installed agy understands `--output-format json`. Resolved once per
# process (a `agy --version` subprocess) and cached — _run_agy consults it on every
# call, and agy cannot change version underneath a running process.
_AGY_JSON_SUPPORT: Optional[bool] = None
_AGY_JSON_SUPPORT_LOCK = threading.Lock()


def supports_json_output() -> bool:
    """True if this agy has print-mode structured output (`--output-format json`).

    agy 1.1.8 added it. Below that the flag is not in agy's parser, so passing it
    risks an arg-parse failure on every call — hence the version gate rather than
    "just try it". An UNPARSEABLE/missing version answers False: the plain-text
    stdout path works on every agy the bridge has ever supported, so it is the safe
    default. Cached for the process.
    """
    global _AGY_JSON_SUPPORT
    with _AGY_JSON_SUPPORT_LOCK:
        if _AGY_JSON_SUPPORT is None:
            version = _parse_agy_version(_get_agy_version() or "")
            _AGY_JSON_SUPPORT = version is not None and version >= JSON_OUTPUT_MIN_VERSION
        return _AGY_JSON_SUPPORT


# Whether the installed agy understands `--disable-slash-commands`. Resolved once
# per process and cached, exactly like _AGY_JSON_SUPPORT.
_AGY_SLASH_GATE: Optional[bool] = None
_AGY_SLASH_GATE_LOCK = threading.Lock()


def supports_disable_slash_commands() -> bool:
    """True if this agy has the `--disable-slash-commands` opt-out (1.1.9+).

    agy 1.1.9 made print mode expand slash commands and skills, so a prompt whose
    first token names one is EXECUTED as that command instead of reaching the
    model. Below 1.1.9 the flag is not in agy's parser (and the expansion doesn't
    happen), so it must not be passed. An unparseable/missing version answers
    False — never pass a flag we can't confirm exists. Cached for the process.
    """
    global _AGY_SLASH_GATE
    with _AGY_SLASH_GATE_LOCK:
        if _AGY_SLASH_GATE is None:
            version = _parse_agy_version(_get_agy_version() or "")
            _AGY_SLASH_GATE = version is not None and version >= SLASH_COMMANDS_MIN_VERSION
        return _AGY_SLASH_GATE


# Whether the installed agy HONORS `--mode` in print mode. Cached for the process,
# like the gates above.
_AGY_PLAN_GATE: Optional[bool] = None
_AGY_PLAN_GATE_LOCK = threading.Lock()


def supports_plan_mode() -> bool:
    """True if this agy honors `--mode plan` in print mode (1.1.12+).

    An unparseable/missing version answers False, and callers must then REFUSE the
    request rather than run it unrestricted -- see PLAN_MODE_MIN_VERSION and
    _check_plan_mode. Cached for the process.
    """
    global _AGY_PLAN_GATE
    with _AGY_PLAN_GATE_LOCK:
        if _AGY_PLAN_GATE is None:
            version = _parse_agy_version(_get_agy_version() or "")
            _AGY_PLAN_GATE = version is not None and version >= PLAN_MODE_MIN_VERSION
        return _AGY_PLAN_GATE


def _guard_plan_mode_prompt(prompt: str) -> None:
    """Raise if agy's slash expansion would eat `prompt` on a plan-mode run.

    Plan mode and `--disable-slash-commands` are MUTUALLY EXCLUSIVE: agy prints
    "warning: --mode plan has no effect while slash command expansion is disabled"
    and runs with plan mode OFF (verified on 1.1.20 -- the run came back
    unrestricted). So a plan-mode call cannot carry the bridge's usual slash
    shield, and the shield has to move here, client-side.

    The rule mirrors agy's own trigger: expansion fires when the prompt's FIRST
    token names a registered command, and a command is a single segment
    ("/schedule"), where a POSIX path meant literally almost always carries a
    second separator ("/etc/hosts …"). So a leading single-segment /token is
    refused and everything else passes. Refusing is the right failure here: the
    registered set includes side-effecting commands (`/goal` starts an autonomous
    long-running task, `/schedule` creates cron jobs) and bridge prompts routinely
    carry text the caller did not author. A false positive costs a rephrase; a
    false negative runs someone else's command.

    Skipped when AGY_BRIDGE_ALLOW_SLASH_COMMANDS=1 -- the same deliberate opt-in
    _agy_base_args honors for callers who WANT `-p "/my-skill <args>"` to invoke a
    skill.
    """
    if _env_truthy("AGY_BRIDGE_ALLOW_SLASH_COMMANDS"):
        return
    stripped = prompt.strip()
    first = stripped.split(maxsplit=1)[0] if stripped else ""
    if first.startswith("/") and "/" not in first[1:] and "\\" not in first:
        raise ValueError(
            f"plan mode cannot run a prompt starting with {first!r}: agy expands a "
            "leading slash command instead of sending it to the model, and plan mode "
            "is incompatible with the --disable-slash-commands shield that normally "
            "blocks that. Rephrase so the prompt does not begin with a command (or "
            "set AGY_BRIDGE_ALLOW_SLASH_COMMANDS=1 to opt in deliberately)."
        )


def plan_from_sandbox(sandbox: Optional[str]) -> bool:
    """Map agent_swarm's per-task `sandbox` onto agy's plan mode.

    Every other backend in a swarm takes a `sandbox` policy, and Antigravity used
    to be the one that silently IGNORED it — so a task written as
    {"backend": "agy", "sandbox": "read-only"} ran completely unrestricted while
    reading as though it were fenced. Plan mode is the first thing agy has that can
    honour that request, so "read-only" now maps onto it.

    The policies agy cannot honour are refused rather than approximated:

    * "read-only"          -> plan mode. Agent-enforced, not an OS boundary; see
                              _agy_base_args and the module SECURITY note.
    * "danger-full-access" -> no restriction, which is what agy does anyway. Saying
                              so explicitly is the point of the name.
    * None (omitted)       -> no restriction. Antigravity's long-standing swarm
                              default, deliberately left alone: flipping it would
                              turn every existing file-writing swarm task into a
                              plan document.
    * "workspace-write"    -> ValueError. agy has NO write scoping to offer: under
                              its own --sandbox the model still wrote a file
                              OUTSIDE the declared workspace (re-verified on 1.1.0),
                              so accepting this would promise a fence that does not
                              exist. The other backends really do scope writes;
                              quietly treating agy's as equivalent is exactly the
                              confusion this function was added to end.
    """
    if sandbox is None or sandbox == "danger-full-access":
        return False
    if sandbox == "read-only":
        return True
    if sandbox == "workspace-write":
        raise ValueError(
            "antigravity cannot scope writes to a workspace, so sandbox="
            "'workspace-write' would promise a fence agy does not have (under its own "
            "--sandbox it still wrote outside the workspace). Use 'read-only' for plan "
            "mode — agy investigates and writes a plan instead of touching anything — "
            "or 'danger-full-access' to state plainly that this worker is unrestricted."
        )
    raise ValueError(
        f"unknown sandbox {sandbox!r} for antigravity; expected 'read-only' or "
        "'danger-full-access' (or omit it)"
    )


AGY_DEFAULT_ENV = "AGENT_INTERN_AGY_DEFAULT"
_AGY_DEFAULTS = ("plan",)


def agy_plan_by_default() -> bool:
    """True when AGENT_INTERN_AGY_DEFAULT=plan: antigravity_ask/continue calls that
    leave `plan` out, and agy swarm tasks with no `sandbox`, run in plan mode. Unset
    or blank keeps today's default (unrestricted). Read per call, not at import.

    An unknown value raises ValueError rather than being ignored the way an unknown
    AGENT_INTERN_BACKENDS name is: this switch asks for a restriction, and a typo
    that quietly ran agy unrestricted would be the one failure that matters. Images
    never read it (image generation has to write its file).
    """
    raw = os.environ.get(AGY_DEFAULT_ENV, "").strip().lower()
    if not raw:
        return False
    if raw in _AGY_DEFAULTS:
        return True
    raise ValueError(
        f"{AGY_DEFAULT_ENV}={os.environ.get(AGY_DEFAULT_ENV)!r} is not a known value; "
        f"valid: {', '.join(_AGY_DEFAULTS)} (or unset for agy's unrestricted default). "
        "Refusing to run agy rather than guess which one was meant."
    )


def resolve_agy_plan(plan: Optional[bool]) -> bool:
    """`plan` as the caller passed it; when left out (None), the AGENT_INTERN_AGY_DEFAULT
    default (see agy_plan_by_default). An explicit True or False always wins."""
    return agy_plan_by_default() if plan is None else bool(plan)


def _agy_default_status() -> Optional[tuple[str, bool, str]]:
    """Status row for AGENT_INTERN_AGY_DEFAULT, or None while it is unset."""
    if not os.environ.get(AGY_DEFAULT_ENV, "").strip():
        return None
    try:
        agy_plan_by_default()
    except ValueError as e:
        return ("default mode", False, str(e))
    return (
        "default mode",
        True,
        f"plan ({AGY_DEFAULT_ENV}): ask/continue without `plan` and swarm tasks without "
        "`sandbox` run in plan mode; images are unaffected",
    )


def _agy_missing_or(unknown: str) -> str:
    """`unknown`, after raising CliNotFound if agy is not installed at all.

    For the version gates: an agy whose version can't be read because there is no agy
    gets the install hint, not "needs agy 1.1.12+ (found unknown)"."""
    if proc_tree.cli_missing(AGY_BIN):
        raise proc_tree.not_found_error("agy", AGY_BIN)
    return unknown


def _check_plan_mode(prompt: str) -> None:
    """Validate a plan-mode request before any quota is spent."""
    if not supports_plan_mode():
        found = _get_agy_version() or _agy_missing_or("unknown")
        raise ValueError(
            f"plan=True needs agy {'.'.join(map(str, PLAN_MODE_MIN_VERSION))}+ "
            f"(found {found}). Older agy accepts --mode and then ignores it in print "
            "mode, so the run would come back fully empowered while reporting "
            "success -- the one failure a restriction must not have. Upgrade agy, or "
            "call without plan."
        )
    _guard_plan_mode_prompt(prompt)


def _normalize_json_schema(schema: Union[dict, str]) -> str:
    """agy's `--json-schema` argument as text, or raise on something unusable.

    Accepts the object form (what an MCP client naturally sends) and pre-encoded
    JSON text, because a model composing a tool call produces either. agy also
    accepts a PATH to a schema file; the bridge deliberately does not, so a string
    that is not JSON is a typo to report rather than a filename to go hunting for
    — silently treating a malformed schema as a path is how you get an
    unschema'd run that still reports success.
    """
    if isinstance(schema, str):
        text = schema.strip()
        try:
            parsed = json.loads(text)
        except ValueError as exc:
            raise ValueError(
                f"schema must be a JSON object or its JSON text ({exc}). A file path "
                "is not accepted here — pass the schema itself."
            ) from exc
    else:
        parsed = schema
        text = json.dumps(schema)
    if not isinstance(parsed, dict):
        raise ValueError(f"schema must be a JSON object, not {type(parsed).__name__}")
    return text


def _check_schema_support() -> None:
    """Refuse a schema request on an agy that has no `--json-schema`.

    1.1.8 added the flag alongside `--output-format json`, so supports_json_output()
    is exactly the right gate — below it the bridge is on the plain-text stdout
    path, where there is no result object to carry structured_output. Refusing
    beats degrading for the same reason plan mode refuses: the caller is going to
    parse what comes back, and prose that isn't the requested shape fails at their
    end instead of ours.
    """
    if not supports_json_output():
        found = _get_agy_version() or _agy_missing_or("unknown")
        raise ValueError(
            f"schema needs agy {'.'.join(map(str, JSON_OUTPUT_MIN_VERSION))}+ "
            f"(found {found}), which is where --json-schema and the structured result "
            "object arrived. Upgrade agy, or call without schema."
        )


def _structured_answer(result: dict, conv_id: str) -> str:
    """The validated `structured_output` object of a schema run, as JSON text.

    agy puts the schema-conforming object in its OWN field and leaves `response`
    alone, and the two are not interchangeable: verified on 1.1.20 that `response`
    on a schema run carries the model's raw emission — the same keys plus agy's own
    `toolAction`/`toolSummary`, and in one run a line of prose ahead of the JSON —
    while `structured_output` was exactly the declared fields. So a missing
    structured_output RAISES rather than falling back to `response`; a caller that
    asked for a schema is about to json.loads this.
    """
    structured = result.get("structured_output")
    if structured is None:
        status = result.get("status")
        raise RuntimeError(
            "agy returned no structured_output for a --json-schema run"
            + (f" (status={status})" if status else "")
            + f" in conversation {conv_id or 'unknown'}. The schema may be invalid, or "
            "this agy may not honour the flag."
        )
    return json.dumps(structured, ensure_ascii=False)


# Whether this agy answers `-p "/usage"` itself instead of sending it to a model.
# Cached for the process, like the gates above.
_AGY_USAGE_GATE: Optional[bool] = None
_AGY_USAGE_GATE_LOCK = threading.Lock()


def supports_print_usage() -> bool:
    """True if this agy answers the read-only `/usage` command in print mode (1.1.11+).

    The gate is a SAFETY gate, not a feature probe. On 1.1.11+ `agy -p "/usage"` is
    answered by the CLI itself — no agent turn, no quota, no conversation left
    behind — so it is free for antigravity_status to call. Below 1.1.11 the same
    argv is a PROMPT: pre-1.1.9 agy hands "/usage" to the model as literal text and
    1.1.9/1.1.10 expand it as a command, either of which spends the user's quota to
    answer a diagnostic that promises to spend none. An unparseable/missing version
    answers False, so we probe only where we know it is free.
    """
    global _AGY_USAGE_GATE
    with _AGY_USAGE_GATE_LOCK:
        if _AGY_USAGE_GATE is None:
            version = _parse_agy_version(_get_agy_version() or "")
            _AGY_USAGE_GATE = version is not None and version >= USAGE_PRINT_MIN_VERSION
        return _AGY_USAGE_GATE


def _read_agy_usage() -> Optional[str]:
    """stdout of `agy -p "/usage"`, or None if it can't be read. Spends no quota.

    NOTE the argv deliberately omits BOTH flags _agy_base_args adds:

    * `--disable-slash-commands` would defeat the entire point — it is what makes
      agy treat a leading "/usage" as literal text, so the prompt would reach the
      model, spend quota, and return prose instead of the quota table. This is the
      one bridge call that WANTS agy's slash handling.
    * `--dangerously-skip-permissions` is pointless here: answering /usage runs no
      tools, and a status probe should not carry a permission opt-out.

    Best-effort by contract: any failure (agy missing, non-zero exit, timeout)
    yields None and the caller simply reports the quota as unreadable. We do NOT
    take _AGY_LOCK: this starts no conversation and so cannot race the state files
    (verified on 1.1.12), and taking it would make a status call queue behind a
    long-running ask.
    """
    try:
        proc = proc_tree.run_captured(
            [AGY_BIN, "--print-timeout", "20s", "-p", "/usage"],
            starts_agent=False,  # a probe, not an agent run
            stdin=subprocess.DEVNULL,
            **_TEXT,
            timeout=25,
            **_spawn_kwargs(),
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return proc.stdout if proc.returncode == 0 else None


def _percent_remaining(value: str) -> Optional[float]:
    """ "99%" -> 99.0; None when the field isn't a percentage."""
    try:
        return float(value.strip().rstrip("%"))
    except ValueError:
        return None


def _parse_usage_table(stdout: str) -> dict[str, list[tuple[str, str, str]]]:
    """agy's `/usage` table grouped by model family: {family: [(limit, remaining, resets)]}.

    agy 1.1.11+ prints one tab-separated record per limit:

        Gemini Models\tWeekly Limit Remaining\t100%\t2026-08-11T18:50:23Z

    i.e. family, limit name, remaining share, reset time. Families keep their
    first-seen order. The limit name loses its " Limit Remaining" tail ("Weekly");
    a family-specific limit keeps its own prefix ("Gemini 4 Argon Weekly", from
    "Gemini 4 Argon Weekly Limit", as agy 1.4.12 prints it). Unrecognized lines are
    skipped rather than raising — agy's format may change again, and a status probe
    must never be the thing that breaks.
    """
    families: dict[str, list[tuple[str, str, str]]] = {}
    for line in stdout.splitlines():
        fields = [f.strip() for f in line.split("\t")]
        if len(fields) < 3 or not fields[0] or not fields[2]:
            continue
        limit = fields[1].removesuffix(" Remaining").removesuffix(" Limit")
        resets = fields[3] if len(fields) > 3 else ""
        families.setdefault(fields[0], []).append((limit or fields[1], fields[2], resets))
    return families


def _family_exhausted(limits: list[tuple[str, str, str]]) -> bool:
    """True if any of a family's limits has 0% left: every call against it fails."""
    return any(_percent_remaining(value) == 0.0 for _, value, _ in limits)


def _parse_usage_rows(stdout: str) -> list[tuple[str, bool, str]]:
    """agy's `/usage` table as status rows, one per model family.

    Keeps the remaining share and drops the reset timestamps — they are the least
    useful column in a one-line status row. A family whose remaining share has hit
    0% is reported NOT ok: every call against it will fail until the window resets,
    which is exactly the kind of thing this tool exists to surface before the user
    spends a call finding out.
    """
    rows: list[tuple[str, bool, str]] = []
    for family, limits in _parse_usage_table(stdout).items():
        detail = ", ".join(f"{name} {value}" for name, value, _ in limits)
        rows.append((f"quota: {family}", not _family_exhausted(limits), detail))
    return rows


def _quota_status_rows() -> list[tuple[str, bool, str]]:
    """Quota rows for _collect_status: agy's own /usage table, or nothing.

    Returns [] on agy older than 1.1.11, which has no free way to report quota (see
    supports_print_usage) — there is nothing to say, and inventing a failing row
    would flip the overall verdict to PROBLEMS FOUND on a perfectly healthy setup.
    Where the command exists but the read fails, we say so in an ok row: the probe
    is a nicety, and its failure is not a broken bridge.
    """
    if not supports_print_usage():
        return []
    out = _read_agy_usage()
    rows = _parse_usage_rows(out) if out else []
    return rows or [("quota", True, 'unreadable (`agy -p "/usage"` failed)')]


# --- quota failures (issue #7) ---------------------------------------------------
# agy's quota is per model FAMILY ("Gemini Models", "Gemini 4 Argon", "Claude and
# GPT models"), but a run that hits one fails with a bare non-zero exit, e.g.
# "Individual quota reached, resets in ~75h". A calling agent reads that as "agy is
# out of quota" and moves the job onto its own, scarcer tokens, when another family
# would have answered for free. So a failed run whose output reads like a quota or
# rate-limit error gets agy's own `/usage` table appended, with the family the call
# drew on and a model to retry with.
#
# The markers are matched only against a FAILED run's stderr/stdout, never an
# answer. A false positive costs one free `/usage` read and an extra paragraph.
_QUOTA_FAILURE_MARKERS = (
    "quota",
    "rate limit",
    "rate-limit",
    "rate_limit",
    "ratelimit",
    "resource_exhausted",
    "resource exhausted",
    "too many requests",
)

# A swarm whose workers all hit the same exhausted family fails N times within a
# second or two. One `/usage` read serves them all.
_QUOTA_REPORT_TTL_S = 30.0
_QUOTA_REPORT_CACHE: Optional[tuple[float, Optional[str]]] = None
_QUOTA_REPORT_LOCK = threading.Lock()


def _looks_like_quota_failure(text: Optional[str]) -> bool:
    low = (text or "").lower()
    return any(m in low for m in _QUOTA_FAILURE_MARKERS)


def _recent_agy_usage() -> Optional[str]:
    """`/usage` stdout for a failure report, shared for _QUOTA_REPORT_TTL_S.

    None where agy has no free `/usage` (see supports_print_usage) or the read
    failed. Unlike antigravity_status, which always reads fresh, a failure report
    only needs the table to be seconds old.
    """
    global _QUOTA_REPORT_CACHE
    if not supports_print_usage():
        return None
    with _QUOTA_REPORT_LOCK:
        cached = _QUOTA_REPORT_CACHE
        if cached is not None and time.monotonic() - cached[0] < _QUOTA_REPORT_TTL_S:
            return cached[1]
        out = _read_agy_usage()
        _QUOTA_REPORT_CACHE = (time.monotonic(), out)
        return out


def _family_prefixes(family: str) -> list[str]:
    """Model-slug prefixes a `/usage` family covers.

    "Gemini 4 Argon" -> ["gemini-4-argon"], "Gemini Models" -> ["gemini"],
    "Claude and GPT models" -> ["claude", "gpt"].
    """
    words = [w for w in family.lower().split() if w not in ("model", "models")]
    return ["-".join(part.split()) for part in " ".join(words).split(" and ") if part.strip()]


def _model_usage_family(model: Optional[str], families) -> Optional[str]:
    """The `/usage` family a model draws on, or None if no family name matches.

    Takes a slug (gemini-4-argon-high) or the human label agy's settings.json holds
    (Gemini 4 Argon (High)). The longest matching family prefix wins, so a model
    with its own family ("Gemini 4 Argon") is not counted under the generic
    "Gemini Models".
    """
    if not model:
        return None
    slug = "-".join(re.sub(r"\s*\([^)]*\)\s*$", "", model).lower().split())
    best: Optional[str] = None
    best_len = 0
    for family in families:
        for prefix in _family_prefixes(family):
            if (slug == prefix or slug.startswith(prefix + "-")) and len(prefix) > best_len:
                best, best_len = family, len(prefix)
    return best


def _agy_settings_model() -> Optional[str]:
    """The `"model"` label in agy's settings.json (what a call without `model` runs
    on, swarm workers included: they copy this file), or None if unset/unreadable."""
    try:
        data = json.loads((AGY_DATA / "settings.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    model = data.get("model") if isinstance(data, dict) else None
    return model if isinstance(model, str) and model.strip() else None


def _quota_failure_note(model: Optional[str]) -> str:
    """Which model families are out of quota and which still have some, for a
    failed run that hit a quota or rate limit. Spends no quota (see _read_agy_usage).
    """
    table = _parse_usage_table(_recent_agy_usage() or "")
    if not table:
        return (
            "agy reported a quota or rate limit, but its `/usage` table could not be "
            "read to say which model family is out. Quota is counted per model family, "
            "so another family may still answer: retry with a different `model` (agy's "
            "`models` list has them), or run antigravity_status."
        )
    lines = ["agy reported a quota or rate limit. Quota left per model family (agy `/usage`):"]
    for family, limits in table.items():
        parts = []
        for name, value, resets in limits:
            empty = _percent_remaining(value) == 0.0
            parts.append(f"{name} {value}" + (f" (resets {resets})" if empty and resets else ""))
        mark = "  <- OUT OF QUOTA" if _family_exhausted(limits) else ""
        lines.append(f"  {family}: {', '.join(parts)}{mark}")

    exhausted = [f for f, limits in table.items() if _family_exhausted(limits)]
    if not exhausted:
        lines.append(
            "No family is at 0%, so this is most likely a short-term rate limit: wait a "
            "little and retry."
        )
        return "\n".join(lines)

    if model:
        ran_on = f"This call ran on {model}"
        family = _model_usage_family(model, table)
    else:
        default = _agy_settings_model()
        ran_on = "This call ran on agy's default model" + (f" ({default})" if default else "")
        family = _model_usage_family(default, table)
    if family in exhausted:
        lines.append(f"{ran_on}, which draws on {family}, and that family is out of quota.")
    elif family:
        lines.append(
            f"{ran_on}, which draws on {family}, and that family still shows quota, so "
            "this may be a short-term rate limit: wait a little and retry."
        )
        return "\n".join(lines)
    else:
        lines.append(f"{ran_on}.")

    models = list_agy_models()
    options = []
    for fam, limits in table.items():
        if _family_exhausted(limits):
            continue
        # Match against every family, so gemini-4-argon-* counts as Gemini 4 Argon
        # and is never offered as a "Gemini Models" example.
        example = next((m for m in models if _model_usage_family(m, table) == fam), None)
        options.append(f'{fam} (e.g. model="{example}")' if example else fam)
    if options:
        lines.append(
            "agy itself is working: retry with a model from a family that still has "
            f"quota: {'; '.join(options)}."
        )
    else:
        lines.append("Every model family is out of quota until the reset times above.")
    return "\n".join(lines)


def _with_quota_note(message: str, output: Optional[str], model: Optional[str] = None) -> str:
    """`message`, plus _quota_failure_note when `output` (a FAILED agy run's stderr
    and stdout) reads like a quota or rate-limit error. The note is a courtesy: if
    building it fails, the original message goes out unchanged."""
    if not _looks_like_quota_failure(output):
        return message
    try:
        return f"{message}\n\n{_quota_failure_note(model)}"
    except Exception:  # noqa: BLE001 — never let the courtesy mask the real error
        log.debug("quota note failed", exc_info=True)
        return message


def _lost_conversation_error(
    stderr: Optional[str], pinned_conv: Optional[str]
) -> Optional[RuntimeError]:
    """The error for a continue whose pinned conversation agy no longer has, or None.

    agy 1.5.20 made an unknown `--conversation` id exit 1 with `error: conversation
    "<id>" not found` before it starts a session (checked live: no model call, zero
    tokens); older agy silently started a new conversation instead. The id comes from
    this workspace's last run, so the likely cause is a conversation deleted since,
    by `agy conversations clean` (1.5.19+) or by hand. The raw exit says what failed
    but not what to do; this says both.
    """
    if not pinned_conv or f'conversation "{pinned_conv}" not found' not in (stderr or ""):
        return None
    return RuntimeError(
        f"agy no longer has the conversation this workspace's continue resumes "
        f"({pinned_conv}); it was probably deleted, for example by `agy conversations "
        "clean`. Nothing ran and no quota was spent. Start a new conversation with "
        "antigravity_ask in this workspace; a continue then resumes that one."
    )


def _parse_json_result(stdout: str) -> Optional[dict]:
    """agy's `--output-format json` result object, or None if stdout isn't one.

    The 1.1.8 shape is a single JSON object: {conversation_id, status, response,
    duration_seconds, num_turns, usage} (plus structured_output when --json-schema
    is used). None means "this isn't structured output" — stdout was plain text,
    empty, or malformed — and the caller falls back to treating stdout as the
    answer. That fallback is what keeps the bridge correct if agy ever silently
    ignores the flag: verified on 1.1.8 that an unrecognised --output-format VALUE
    is dropped without error and prints plain text, so a bad/removed format must
    never surface as a crash.

    BANNER TOLERANCE: the object is located rather than assumed to be the whole of
    stdout. agy 1.1.10 started printing a non-blocking advisory banner when the
    same conversation is already open in another CLI instance — precisely the
    shape *_continue and the swarm can produce. A banner prefixed to (or appended
    after) the result would fail a strict startswith("{") test, and the caller's
    fallback would then hand the user a raw JSON blob instead of an answer. We
    scan for the first "{" that decodes to a result object, so leading and
    trailing chatter are both absorbed. Plain text still answers None: the scan
    requires a decodable object carrying the contractual `response` key.
    """
    text = (stdout or "").strip()
    decoder = json.JSONDecoder()
    start = text.find("{")
    while start != -1:
        try:
            obj, _end = decoder.raw_decode(text, start)
        except json.JSONDecodeError:
            obj = None
        if isinstance(obj, dict) and "response" in obj:
            return obj
        start = text.find("{", start + 1)
    return None


# workspace -> conversation id, recorded from agy's own `--output-format json`
# result. Preferred over last_conversations.json for continue-pinning: it is the
# id of the run THIS bridge just made, whereas last_conversations.json is shared
# state agy rewrites for every session — including the user's own interactive TUI
# work in the same folder. Process-local by design; on a fresh server it is empty
# and pinning falls back to last_conversations.json exactly as before.
_CONV_BY_WORKSPACE: dict[str, str] = {}
_CONV_BY_WORKSPACE_LOCK = threading.Lock()


def _record_conv_id(workspace: str, conv_id: str) -> None:
    """Remember the conversation agy just used for `workspace`."""
    if not conv_id:
        return
    with _CONV_BY_WORKSPACE_LOCK:
        _CONV_BY_WORKSPACE[os.path.normcase(workspace)] = conv_id


def _recorded_conv_id(workspace: str) -> Optional[str]:
    """The conversation this process last ran in `workspace`, if any."""
    with _CONV_BY_WORKSPACE_LOCK:
        return _CONV_BY_WORKSPACE.get(os.path.normcase(workspace))


def _resolve_and_read(pinned_conv: Optional[str], workspace: str, start: float) -> str:
    """Resolve the conversation id for this run and return its final response.

    Resolution order: the pinned id (continue), then the workspace's recorded
    id, then the newest brain dir touched since `start`. Raises if none resolve.
    """
    conv_id = pinned_conv or _read_last_conv_id(workspace) or _find_newest_conv_after(start)
    log.debug("resolved conv_id=%s", conv_id)
    if conv_id is None:
        raise RuntimeError(
            f"No conversation found after agy run (workspace={workspace}). "
            f"Check {LAST_CONVERSATIONS} and {BRAIN_DIR}."
        )
    return _read_response(conv_id)


# Cache of the `agy models` slug list for this process. agy silently ignores an
# unknown --model (falls back to the settings.json default with NO error), so we
# validate a requested slug against this list and fail loudly on a typo — the way
# codex/copilot reject an unknown model. Populated (once) on first validation.
_AGY_MODELS_CACHE: Optional[list[str]] = None
_AGY_MODELS_LOCK = threading.Lock()


def _parse_models_output(stdout: str) -> list[str]:
    """Slugs from `agy models` stdout — the first field of each line.

    agy 1.1.11 made the subcommand machine-readable and its lines are now
    TAB-SEPARATED records, `<slug>\\t<human label>`:

        gemini-3.6-flash-high\tGemini 3.6 Flash (High)

    where 1.1.8 printed the bare slug. The change is undocumented and lands
    between two verified points: the canary test below was green on 1.1.10, and
    issue #3 reports the tab-separated rejection on 1.1.11, where this bridge saw
    it on 1.1.12. Reading the whole line as the slug rejected EVERY valid model,
    silently killing the `model` argument on all three antigravity tools —
    verified live on 1.1.12 through this bridge:
    antigravity_ask(model="gemini-3.6-flash-high") raised "unknown agy model
    'gemini-3.6-flash-high'; expected one of: gemini-3.6-flash-high<TAB>Gemini 3.6
    Flash (High), ...", an error listing the very slug it had just refused. Keeping
    only the first field reads both formats: a bare-slug line has no tab and
    survives unchanged.

    Fields that contain whitespace are dropped: a slug never has a space, so such
    a line is chatter (a progress or status line), not a model. 1.1.12 also moved
    "Fetching available models..." off stdout onto stderr, so on this version the
    guard costs nothing — it is there for the older/newer builds that print it.

    (1.1.12's changelog advertises `--output-format json` for the `models` and
    `agents` subcommands, but the shipped 1.1.12 binary has no such flag: `agy
    models --output-format json` exits 1 with "flags provided but not defined:
    -output-format", and `agy models --help` lists only -h/--help. TSV is the only
    machine-readable form the subcommand actually has, so we parse it.)
    """
    slugs: list[str] = []
    for line in stdout.splitlines():
        slug = line.split("\t", 1)[0].strip()
        if slug and not any(c.isspace() for c in slug):
            slugs.append(slug)
    return slugs


def list_agy_models() -> list[str]:
    """Model slugs reported by `agy models`, cached for the process ([] if unreadable).

    Runs `agy models` with stdin CLOSED — the subcommand otherwise blocks waiting
    on an interactive terminal (the same reason `-p` is spawned with DEVNULL
    stdin). Any failure (agy missing, non-zero exit, timeout) yields [], which
    callers treat as "can't validate" and pass a requested label through unchecked
    rather than wrongly rejecting it.

    Line parsing lives in _parse_models_output, which tracks agy 1.1.12's switch to
    tab-separated `<slug>\\t<label>` records.
    """
    global _AGY_MODELS_CACHE
    with _AGY_MODELS_LOCK:
        if _AGY_MODELS_CACHE is not None:
            return _AGY_MODELS_CACHE
        names: list[str] = []
        try:
            proc = proc_tree.run_captured(
                [AGY_BIN, "models"],
                starts_agent=False,  # a probe, not an agent run
                stdin=subprocess.DEVNULL,
                **_TEXT,
                timeout=20,
                **_spawn_kwargs(),
            )
            if proc.returncode == 0:
                names = _parse_models_output(proc.stdout or "")
        except (OSError, subprocess.SubprocessError):
            names = []
        _AGY_MODELS_CACHE = names
        return names


def validate_model(model: Optional[str]) -> Optional[str]:
    """Return `model` unchanged, or raise ValueError if it isn't a known agy slug.

    agy accepts --model but SILENTLY falls back to the settings.json default on an
    unknown model (pre-1.1.2), so a typo would quietly run the wrong one. We reject
    it up front, listing the valid slugs. If the list can't be read (agy missing or
    the models call failed), validation is skipped and the value passes through
    — better than blocking a real model just because we couldn't enumerate them.

    Matching is EXACT against `agy models`, so agy 1.1.5's switch from human labels
    ("Gemini 3.1 Pro (High)") to slugs (gemini-3.1-pro-high) is surfaced here as a
    loud rejection listing the new names, not a silent run on the wrong model. The
    same exactness is what turns a model agy RETIRES into a loud failure rather
    than a silent fallback — 1.1.25 dropped the whole gemini-3.5-flash family.

    A BASE name, a listed slug minus its effort suffix (gemini-4-argon for
    gemini-4-argon-high), is accepted too: `agy models` lists only suffixed slugs,
    but agy runs the base name on the family's default effort. Verified live on
    1.5.1 for the Gemini families only: `--model gemini-4-argon` and `--model
    gemini-3.8-flash` both answered. Any other listed family's base name
    (gpt-oss-120b, ...) is passed to agy the same way without having been tried.
    Still exact per name, so a base name agy no longer lists any slug for fails.
    """
    if not model:
        return model
    known = list_agy_models()
    bases = _agy_base_names(known)
    if known and model not in known and model not in bases:
        hint = f" (or a base name without the effort: {', '.join(bases)})" if bases else ""
        raise ValueError(f"unknown agy model {model!r}; expected one of: {', '.join(known)}{hint}")
    return model


# The effort suffixes agy puts on its model slugs (gemini-4-argon-high). Matched
# whole, so a base name never swallows part of a version number.
_AGY_EFFORT_SUFFIXES = ("minimal", "low", "medium", "high", "xhigh", "max")
_AGY_EFFORT_RE = re.compile(r"^(.+)-(?:" + "|".join(_AGY_EFFORT_SUFFIXES) + r")$")


def _agy_base_names(slugs: list[str]) -> list[str]:
    """The effort-less base names of `slugs`, in first-seen order: gemini-4-argon
    for gemini-4-argon-{low,medium,high}. A slug without an effort suffix
    (gpt-oss-120b, if agy listed it bare) yields nothing: it is its own name."""
    bases: list[str] = []
    for slug in slugs:
        m = _AGY_EFFORT_RE.match(slug)
        if m and m.group(1) not in bases:
            bases.append(m.group(1))
    return bases


def _agy_base_args(timeout_s: int, plan: bool = False) -> list[str]:
    """agy's argv prefix: binary, print deadline, and the headless permission opt-out.

    --dangerously-skip-permissions is REQUIRED as of agy 1.1.3, which stopped
    headless `-p` from auto-approving tools: a tool needing permission is now
    soft-denied (print mode can't prompt), agy exits 0 having done nothing, and
    only stderr names the allow-rule. That denies even a plain file read, so
    without this flag every tool-using bridge call is dead — verified on 1.1.3.
    The flag is what agy's own notice recommends; it restores the pre-1.1.3
    behaviour the SECURITY note in the module docstring already describes.

    ORDER MATTERS: it must come BEFORE `-p`. agy's `-p`/`--print` takes the prompt
    as its VALUE, so `-p --dangerously-skip-permissions <task>` parses the flag as
    the prompt and silently drops <task> (verified on 1.1.3 — agy replied with a
    description of the flag). Every caller appends `-p` LAST for this reason.

    --disable-slash-commands is REQUIRED as of agy 1.1.9, which made print mode
    expand slash commands and skills instead of passing them to the model as text.
    A prompt whose FIRST token names a registered command is then executed as that
    command and never reaches the model — verified live on 1.1.10 through this
    bridge: antigravity_ask("/help") returned agy's own help page, not an answer.
    That is not merely wrong output: agy's registered set includes side-effecting
    commands (`/goal` starts an autonomous long-running task, `/schedule` creates
    cron jobs), and bridge prompts routinely carry text the caller did not author,
    so an untrusted string starting with "/schedule ..." would run it. Prompts
    beginning with a POSIX path ("/etc/hosts …") are unaffected — they match no
    command — but that is luck, not a boundary. Version-gated because the flag
    does not exist before 1.1.9 (see supports_disable_slash_commands).

    Set AGY_BRIDGE_ALLOW_SLASH_COMMANDS=1 to keep agy's expansion — the deliberate
    opt-in for callers who WANT `-p "/my-skill <args>"` to invoke a skill.

    `plan` adds agy 1.1.12's `--mode plan`, and it REPLACES the slash shield rather
    than joining it: agy refuses the combination, printing "warning: --mode plan has
    no effect while slash command expansion is disabled" and then running with plan
    mode off. Passing both would therefore produce exactly the outcome plan mode
    exists to prevent — an unrestricted run that looks restricted — so the flags are
    exclusive here and _guard_plan_mode_prompt carries the shield client-side
    instead. Gate on supports_plan_mode() and validate via _check_plan_mode BEFORE
    calling; below 1.1.12 agy parses --mode and ignores it in print mode.

    --dangerously-skip-permissions STAYS in plan mode, which sounds contradictory
    and is not: verified on 1.1.20 that plan survives it. A file write and a shell
    command were both refused and diverted into a plan artifact under agy's own
    brain dir even when the prompt insisted ("do it now", "do not plan it"), while
    a file READ answered normally. Dropping the skip flag would instead reintroduce
    1.1.3's soft-deny and kill the reads plan mode exists to allow. Note what this
    does and does not buy: it is agent-enforced, like Copilot's and Cursor's modes,
    NOT an OS boundary — see the SECURITY note in the module docstring.
    """
    args = [AGY_BIN, "--print-timeout", f"{timeout_s}s", "--dangerously-skip-permissions"]
    if plan:
        args.extend(["--mode", "plan"])
    elif supports_disable_slash_commands() and not _env_truthy("AGY_BRIDGE_ALLOW_SLASH_COMMANDS"):
        args.append("--disable-slash-commands")
    return args


# What agy 1.2.0+ prints on stderr when --print-timeout expires with the turn still
# running — "[agy] print timeout after 25s with turn in progress; returning partial
# output" (verified on 1.2.10). It is the ONLY sign the turn was cut short.
_PRINT_TIMEOUT_MARK = "print timeout after"


def _print_timed_out(stderr: Optional[str]) -> bool:
    """True if agy's stderr says --print-timeout expired before the turn finished."""
    return _PRINT_TIMEOUT_MARK in (stderr or "")


def _print_timeout_error(
    timeout_s: int, partial: str = "", resumable: bool = False
) -> RuntimeError:
    """The error for a turn agy cut off at --print-timeout.

    agy 1.2.0 changed what an expired --print-timeout does: instead of failing, it
    hands back whatever partial output it has, exits 0, and reports status SUCCESS.
    Verified on 1.2.10: a 25 s timeout on a long essay came back as 9177 characters
    ending mid-sentence, exit 0, `"status":"SUCCESS"` — only stderr said otherwise.
    Taken at face value that is a truncated answer passed off as a whole one, so the
    bridge keeps its pre-1.2.0 contract instead: a timeout is an error. The partial
    text rides along in the message rather than being thrown away, labelled as cut.

    It does not point the caller at antigravity_continue. Resuming the conversation
    works, but verified on 1.2.10 that the history agy keeps for the cut turn is not
    the text it printed — asked for its last words, it quoted a sentence from well
    before where stdout ended — so "pick up where it stopped" is not on offer.

    What IS on offer when `resumable` (the conversation was recorded for this
    workspace): a new turn that answers from what the cut turn gathered. A research
    turn is mostly tool calls, so agy is often cut before writing ANY answer and
    `response` is empty (verified on 1.5.20: a 45 s web-research turn came back
    with response "" after three searches and a fetch). Continuing that conversation
    with "no more tools, answer from what you gathered" returned a full summary of
    those tool results in 40 s, so the work is in the history, not lost (issue #14).
    """
    partial = (partial or "").strip()
    if partial:
        msg = (
            f"agy hit its {timeout_s}s timeout before finishing, so it returned only part "
            "of an answer."
        )
    else:
        msg = (
            f"agy hit its {timeout_s}s timeout while it was still working (searching, "
            "reading or running tools), before it had written any of its answer, so "
            "nothing came back."
        )
    if resumable:
        msg += (
            " The work is not lost: the conversation is saved for this workspace. Call "
            'antigravity_continue with the same workspace and a prompt such as "Stop '
            'using tools and answer from what you have gathered so far". Raise '
            'timeout_s, or ask for less per call (e.g. "open at most 6 pages").'
        )
    else:
        msg += " Raise timeout_s, or split the task into smaller ones."
    if partial:
        msg += f"\n\n--- partial answer, cut off mid-turn ({len(partial)} chars) ---\n{partial}"
    return RuntimeError(msg)


# agy 1.4.11 added `finished_reason` to the `--output-format json` result and the
# stream-json result event. It is present only when the turn ended early, and the
# changelog names three values: print_timeout, interrupted and error. Like the
# 1.2.0 timeout, such a run can still exit 0 with status SUCCESS (verified on
# 1.4.12 for print_timeout), so the field, not the status, says the answer is cut.
_FINISHED_EARLY_REASONS = ("print_timeout", "interrupted", "error")


def _finished_reason(result: Optional[dict]) -> Optional[str]:
    """agy's `finished_reason` from a json/stream-json result, or None if absent."""
    reason = (result or {}).get("finished_reason")
    return reason if isinstance(reason, str) and reason else None


def _finished_early_error(
    reason: str, partial: str, stderr: Optional[str], model: Optional[str]
) -> RuntimeError:
    """The error for a turn agy says it ended early for a reason other than a timeout.

    Same contract as _print_timeout_error: a cut-short answer is an error, and the
    partial text rides along, labelled as cut, instead of being passed off as whole.
    """
    msg = f"agy ended the turn early (finished_reason={reason}), so its answer is incomplete."
    stderr = (stderr or "").strip()
    if stderr:
        msg += f"\nstderr: {stderr[-1000:]}"
    msg = _with_quota_note(msg, stderr, model)
    partial = (partial or "").strip()
    if partial:
        msg += f"\n\n--- partial answer, cut off mid-turn ({len(partial)} chars) ---\n{partial}"
    return RuntimeError(msg)


def _build_agy_args(
    prompt: str,
    workspace: str,
    continue_conv: bool,
    timeout_s: int,
    model: Optional[str] = None,
    output_format: Optional[str] = None,
    plan: bool = False,
    schema: Optional[str] = None,
) -> tuple[list[str], Optional[str]]:
    """Build agy's argv and resolve the pinned conversation id for continue mode.

    `model` (when given) becomes agy's `--model <label>` — verified working in
    print mode on 1.0.16; validate it via validate_model before calling this.

    `output_format` adds agy 1.1.8's `--output-format` — "json" for a single result
    object (the plain ask/continue path, see _parse_json_result) or "stream-json"
    for the live NDJSON event stream (the watched runners, see _StreamWatch). It is
    OPT-IN per caller, not folded into _agy_base_args, because the swarm workers
    build their own argv there and have no use for it. Gate it on
    supports_json_output() — the flag does not exist before 1.1.8.

    The base args carry --dangerously-skip-permissions (see _agy_base_args: it is
    load-bearing on agy 1.1.3+, not the no-op it was through 1.1.2). We still do
    NOT pass --sandbox: on 1.0.6+ it blocks only terminal/shell commands, not
    write_to_file/FS or network egress, so it is no real boundary; and a
    sandbox-blocked terminal run writes no JSONL transcript for us to read. No agy
    flag makes print mode safe; see the module docstring's SECURITY note.
    """
    args = _agy_base_args(timeout_s, plan)
    if output_format:
        args.extend(["--output-format", output_format])
    if schema:
        # agy 1.1.8's --json-schema, same release as --output-format json. Pairs with
        # either JSON form: on "json" the validated object lands in the result's
        # structured_output field, on "stream-json" in the terminal result event.
        # Passed as inline text rather than a temp file (agy accepts both) — argv is
        # a list, so there is no quoting to get wrong and no file to clean up.
        args.extend(["--json-schema", schema])
    if model:
        args.extend(["--model", model])
    pinned_conv: Optional[str] = None
    if continue_conv:
        # Pin to the exact conversation rooted at this workspace instead of `-c`
        # ("most recent"), which could resume a conversation started elsewhere in
        # between. Prefer the id agy itself reported for our last run here (exact,
        # and immune to anything else rewriting agy's shared state), then the
        # workspace's entry in last_conversations.json, then -c.
        pinned_conv = _recorded_conv_id(workspace) or _read_last_conv_id(workspace)
        if pinned_conv:
            args.extend(["--conversation", pinned_conv])
        else:
            args.append("-c")
    args.extend(["-p", prompt])
    return args, pinned_conv


def _run_agy(
    prompt: str,
    workspace: str,
    continue_conv: bool,
    timeout_s: int,
    model: Optional[str] = None,
    plan: bool = False,
    schema: Optional[str] = None,
    pin: bool = True,
    resume_hint: bool = True,
) -> str:
    """Run one agy print-mode call under _AGY_LOCK and return its answer.

    `pin=False` runs without recording the conversation id for this workspace, so
    the run cannot become the thread a later antigravity_continue resumes. The
    swarm's serialized fallback (swarm._run_text_worker_serialized) passes it for
    the same reason codex workers pass `pin=False`: a swarm is N independent
    one-shot tasks, and letting the last one to finish claim the workspace's
    continue slot would silently redirect the user's next continue.

    `resume_hint=False` keeps the "answer from what you gathered" advice out of a
    timeout error (see _print_timeout_error). antigravity_image passes it: its
    conversation is pinned, but a continue there would answer in text, not draw.
    """
    use_json = supports_json_output()
    args, pinned_conv = _build_agy_args(
        prompt,
        workspace,
        continue_conv,
        timeout_s,
        model,
        output_format="json" if use_json else None,
        plan=plan,
        schema=schema,
    )

    with _AGY_LOCK:
        start = time.time()
        log.debug(
            "running agy: continue=%s pinned=%s workspace=%s timeout=%ss prompt_chars=%d",
            continue_conv,
            pinned_conv,
            workspace,
            timeout_s,
            len(prompt),
        )
        proc = proc_tree.run_captured(
            args,
            cwd=workspace,
            stdin=subprocess.DEVNULL,
            **_TEXT,
            timeout=timeout_s + 30,
            **_spawn_kwargs(),  # keep agy's TTY writes out of the host terminal
        )
        log.debug("agy exited %s in %.1fs", proc.returncode, time.time() - start)
        stdout_answer = (proc.stdout or "").strip()
        result = _parse_json_result(stdout_answer) if use_json else None
        reason = _finished_reason(result)
        if _print_timed_out(proc.stderr) or reason == "print_timeout":
            # Checked BEFORE the exit code: agy 1.5.0 made an expired --print-timeout
            # exit 3 (status ERROR, finished_reason print_timeout, the partial text
            # in `response`), where 1.2.0-1.4.x exited 0. Both are the same cut turn
            # and get the same error — see _print_timeout_error. Still record the
            # conversation: it is this workspace's newest thread, and leaving the
            # previous id in place would point a later continue at an older one.
            conv_id = (result or {}).get("conversation_id") or ""
            if conv_id and pin:
                _record_conv_id(workspace, conv_id)
            stats.note_flag("timeout")  # agy's own deadline, not a generic error
            stats.note_usage((result or {}).get("usage"))
            partial = (result.get("response") or "") if result is not None else stdout_answer
            raise _print_timeout_error(
                timeout_s,
                partial,
                resumable=pin and resume_hint and bool(conv_id or pinned_conv),
            )
        if proc.returncode != 0:
            lost = _lost_conversation_error(proc.stderr, pinned_conv)
            if lost is not None:
                raise lost
            raise RuntimeError(
                _with_quota_note(
                    f"agy exited {proc.returncode}\n"
                    f"stderr: {proc.stderr[-1000:]}\n"
                    f"stdout: {proc.stdout[-500:]}",
                    f"{proc.stderr}\n{proc.stdout[-2000:]}",
                    model,
                )
            )

        # agy 1.0.15 fixed the print-mode stdout bug (Windows): `agy -p` now writes
        # its clean final answer straight to stdout — verified empirically that it
        # carries only the answer, not the tool-calling narration. Prefer stdout
        # when present: it needs no transcript-schema parsing and no flush poll,
        # sidestepping the bridge's biggest fragility (agy's undocumented JSONL/
        # SQLite formats). Older agy — and, per the 1.0.15 changelog, non-Windows
        # platforms — still leave stdout empty; those fall through to the
        # transcript/.db scrape below, unchanged. A --sandbox run likewise writes
        # nothing to stdout, so it too uses the fallback. (stdout_answer is read above,
        # before the exit check.)
        #
        # agy 1.1.8+: stdout is a structured result object rather than bare text
        # (we asked for it via --output-format json). Parsing it beats trusting the
        # text layout — `response` is a contractual field, and `conversation_id`
        # tells us EXACTLY which conversation this run used instead of inferring it
        # from shared state. Record that id so a later continue pins to this thread.
        # A None result means agy gave us plain text after all (an agy that ignored
        # the flag), which falls through to the text path below unchanged.
        if reason in _FINISHED_EARLY_REASONS:
            # Exit 0 and status SUCCESS, but the turn was cut (interrupted or error;
            # a timeout was handled above) — see _FINISHED_EARLY_REASONS. Record the
            # conversation for the same reason as above.
            conv_id = (result or {}).get("conversation_id") or ""
            if conv_id and pin:
                _record_conv_id(workspace, conv_id)
            stats.note_usage((result or {}).get("usage"))  # the tokens were spent all the same
            partial = (result.get("response") or "") if result is not None else stdout_answer
            raise _finished_early_error(reason, partial, proc.stderr, model)
        if reason:
            # A value newer than this bridge. The field is documented as present only
            # on an early end, but its vocabulary may grow; like an unexpected status,
            # note it rather than discard what may be a whole answer.
            log.warning("agy reported finished_reason=%s; returning its answer", reason)
        if schema is not None and result is None:
            raise RuntimeError(
                "agy produced no structured result object for a --json-schema run "
                "(it fell back to plain text). The schema contract cannot be met, and "
                "returning prose to a caller that asked for a shape would fail at their "
                "end instead of here."
            )
        if result is not None:
            stats.note_usage(result.get("usage"))  # usage statistics only
            conv_id = result.get("conversation_id") or ""
            if conv_id:
                if pin:
                    _record_conv_id(workspace, conv_id)
                pinned_conv = pinned_conv or conv_id
            status = result.get("status")
            if schema is not None:
                # The schema run's contract is structured_output, not `response` —
                # see _structured_answer for why the two are not interchangeable.
                return _structured_answer(result, conv_id)
            answer = (result.get("response") or "").strip()
            log.debug(
                "agy json result: status=%s conv=%s answer_chars=%d",
                status,
                conv_id,
                len(answer),
            )
            if answer:
                # An unexpected status with a real answer is not worth discarding
                # the answer over — agy's status vocabulary may grow — so note it
                # and hand the answer back.
                if status and status != "SUCCESS":
                    log.warning("agy reported status=%s but returned an answer", status)
                return answer
            if status and status != "SUCCESS":
                raise RuntimeError(
                    f"agy reported status={status} with no response "
                    f"(conversation {conv_id or 'unknown'})."
                    + (f"\nstderr: {proc.stderr[-1000:]}" if proc.stderr else "")
                )
            # SUCCESS but an empty response: fall through to the transcript scrape.
        elif stdout_answer:
            log.debug("using agy stdout answer (%d chars)", len(stdout_answer))
            return stdout_answer

        # stdout empty (older agy / non-Windows / --sandbox): read agy's transcript.
        # agy has already exited 0, so the transcript is usually ready at once;
        # poll briefly to absorb filesystem-flush lag instead of a fixed sleep.
        deadline = time.time() + _RESPONSE_POLL_DEADLINE_S
        while True:
            try:
                return _resolve_and_read(pinned_conv, workspace, start)
            except RuntimeError as exc:
                # Retries transient resolution/flush lag. A persistent failure
                # (e.g. the SQLite-migration "transcript not found" from
                # _read_response) is caught here too and surfaces only after the
                # deadline; that small delay is an accepted tradeoff for keeping
                # this loop simple.
                if time.time() >= deadline:
                    # agy exited 0 but wrote neither stdout nor a readable
                    # transcript, so the scrape failure is a symptom, not the
                    # cause — and agy puts the cause on stderr (1.1.3+ soft-denies
                    # a tool print mode can't prompt for and names the allow-rule
                    # needed). Surface that instead of a bare "transcript not
                    # found", which reads as a bridge/schema bug.
                    stderr_tail = (proc.stderr or "").strip()
                    if stderr_tail:
                        raise RuntimeError(
                            f"{exc}\nagy exited 0 but produced no answer — "
                            f"stderr: {stderr_tail[-1000:]}"
                        ) from exc
                    raise
                time.sleep(_RESPONSE_POLL_INTERVAL_S)


# What the host model is told when the user pressed Stop in a watch window.
STOPPED_ADVICE = (
    "Files it had already changed stay changed. Do not start it again unless the user asks."
)
STOPPED_LATE = "The user pressed Stop on this run, so the answer below may be cut short."


async def _run_with_progress(
    run_fn, args: tuple, ctx: "Optional[Context]", timeout_s: int, label: str = "agy"
) -> str:
    """Run a blocking CLI call off the event loop, emitting MCP progress while it works.

    `run_fn(*args)` is the synchronous runner (e.g. _run_agy or
    codex_bridge.run_codex); it executes in a worker thread so the event loop stays
    free to send progress. When `ctx` is None — direct/test calls, or a client that
    sent no progressToken — this is just a threaded call with no notifications.
    Progress is a coarse time bar (elapsed / timeout_s): neither CLI exposes a real
    percentage, so a smooth elapsed fraction is the honest approximation. `label`
    names the backend in the progress message ("agy" or "codex"). Progress
    reporting is best-effort and never fails the run.

    A cancelled call (the client's notifications/cancelled, or the host shutting the
    request down) kills the process trees this call started: cancelling the asyncio
    task alone would leave the worker thread and its CLI running to their timeout.
    The call is made proc_tree.CURRENT_CALL before the thread starts, and
    asyncio.to_thread copies the context, so proc_tree.popen files each process
    under it. A watched run goes through here too: its window's Stop button ends the
    same call (watch_server._watch_stop), and the caller is told who ended it.
    """
    call = proc_tree.Call()
    began = time.monotonic()
    token = proc_tree.CURRENT_CALL.set(call)
    try:
        task = asyncio.ensure_future(asyncio.to_thread(run_fn, *args))
    finally:
        proc_tree.CURRENT_CALL.reset(token)
    try:
        if ctx is not None:
            start = time.monotonic()
            while not task.done():
                await asyncio.sleep(_PROGRESS_NOTIFY_INTERVAL_S)
                elapsed = time.monotonic() - start
                try:
                    await ctx.report_progress(
                        progress=min(elapsed, float(timeout_s)),
                        total=float(timeout_s),
                        message=f"{label} running ({int(elapsed)}s)",
                    )
                except Exception:  # noqa: BLE001 — progress is cosmetic; never break the run
                    pass
        answer = await task  # re-raises any error from the worker thread
    except asyncio.CancelledError:
        # Off the event loop (wait=False): taskkill can take seconds.
        n = proc_tree.cancel_call(call, wait=False)
        log.info("%s call cancelled; stopping %d agent process tree(s)", label, n)
        raise
    except Exception as e:
        if not call.stopped:
            raise
        stats.note_flag("cancelled")
        raise RuntimeError(
            f"The user stopped this {label} run from its watch window after "
            f"{time.monotonic() - began:.0f}s, so there is no answer. {STOPPED_ADVICE}"
        ) from e
    if call.stopped:  # it finished, or left something readable, while being stopped
        return f"[agent-intern] {STOPPED_LATE}\n\n{answer}"
    return answer


def _existing_conv_names() -> set[str]:
    """Names of brain conversation dirs that exist right now (snapshot)."""
    if not BRAIN_DIR.exists():
        return set()
    return {c.name for c in BRAIN_DIR.iterdir() if c.is_dir()}


def _newest_new_conv(start: float, exclude: set[str]) -> Optional[str]:
    """Newest brain dir touched since `start` whose name is NOT in `exclude`.

    Used to lock streaming onto *this* run's brand-new conversation, ignoring any
    other recently-finished one — without this, agy's initial blind window (the
    transcript can stay empty ~15 s) would resolve to a prior conversation and
    emit its steps as if they were ours.
    """
    if not BRAIN_DIR.exists():
        return None
    best, best_mtime = None, start - 2
    for child in BRAIN_DIR.iterdir():
        if not child.is_dir() or child.name in exclude:
            continue
        try:
            mtime = child.stat().st_mtime
        except OSError:
            continue
        if mtime > best_mtime:
            best, best_mtime = child.name, mtime
    return best


def _run_agy_watched(
    prompt: str,
    workspace: str,
    continue_conv: bool,
    timeout_s: int,
    model: Optional[str] = None,
    plan: bool = False,
    schema: Optional[str] = None,
) -> str:
    """Like _run_agy, but open a live browser "watch" view. EXPERIMENTAL.

    agy runs headless (console-detached, no leak); alongside it, the bridge serves
    a small localhost page and opens your browser to it, live-streaming agy's steps
    (narration + the real commands it runs). The return value is identical to
    antigravity_ask. The viewer is best-effort and cross-platform (any browser); if
    it can't open, the run still completes normally.

    On agy 1.1.8+ the steps come from agy's OWN typed event stream
    (--output-format stream-json, parsed by _StreamWatch), so the viewer no longer
    depends on scraping the undocumented JSONL transcript — and the answer comes
    from the stream's terminal `result` event, matching antigravity_ask exactly.
    Older agy keeps the transcript-polling path (_WatchFeed) unchanged.
    """
    use_stream = supports_json_output()
    args, pinned_conv = _build_agy_args(
        prompt,
        workspace,
        continue_conv,
        timeout_s,
        model,
        output_format="stream-json" if use_stream else None,
        plan=plan,
        schema=schema,
    )

    with _AGY_LOCK:
        start = time.time()
        title = prompt.strip().splitlines()[0] if prompt.strip() else ""
        if len(title) > 200:
            title = title[:200].rsplit(" ", 1)[0] + "…"
        # In continue mode, seed the viewer with the prior turns so it reads as one
        # ongoing conversation instead of a blank new window. This still reads the
        # transcript: stream-json describes only the CURRENT run, and prior turns are
        # history. It is cosmetic and already degrades to [] when unreadable.
        history = _read_agy_history(pinned_conv) if (continue_conv and pinned_conv) else []
        # A call without `model` runs on settings.json's model (see _agy_settings_model).
        rid = _watch_begin(
            title,
            start,
            timeout_s,
            prompt=prompt,
            history=history,
            model=model or _agy_settings_model() or "",
        )
        stream = _StreamWatch(rid, start) if use_stream else None
        feed = None if use_stream else _WatchFeed(pinned_conv, start, rid)
        try:
            port = _ensure_watch_server()
            _open_watch_window(_watch_url(port, rid), rid)
        except Exception:  # noqa: BLE001 - the viewer is best-effort, never fatal
            pass

        proc = proc_tree.popen(
            args,
            cwd=workspace,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            **_TEXT,
            bufsize=1,  # line-buffered: stream-json events are consumed as they land
            **_spawn_kwargs(),  # agy stays headless; the browser is the viewer
        )
        # Both pipes must be drained regardless of mode, or a big stdout fills the OS
        # pipe buffer and hangs agy into a false timeout (see _drain_pipe). With
        # stream-json the stdout drain doubles as the live event parser (_pump_pipe).
        if stream is not None:
            out_t, _out = _pump_pipe(proc.stdout, stream.feed_line)
        else:
            out_t, _out = _drain_pipe(proc.stdout)
        err_t, err_chunks = _drain_pipe(proc.stderr)
        hard_deadline = start + timeout_s + 30
        while proc.poll() is None:
            if time.time() > hard_deadline:
                proc_tree.kill_tree(proc)  # the grandchild must die too — see proc_tree
                stats.note_flag("timeout")  # popen, unlike run_captured, notes nothing
                _watch_finish(rid, "error", "(timed out)", time.time() - start)
                raise RuntimeError(f"agy timed out after {timeout_s + 30}s (watched)")
            if feed is not None:
                feed.pump()
            time.sleep(_PROGRESS_POLL_INTERVAL_S)
        if feed is not None:
            feed.pump()  # drain transcript entries flushed right before exit
        out_t.join(timeout=5)  # let the last events land before reading the result
        err_t.join(timeout=5)
        reason = _finished_reason(stream.result if stream is not None else None)
        if _print_timed_out("".join(err_chunks)) or reason == "print_timeout":
            # Before the exit code, as in _run_agy: agy 1.5.0+ exits 3 here, older 0.
            if stream is not None and stream.conv_id:
                _record_conv_id(workspace, stream.conv_id)
            stats.note_flag("timeout")
            stats.note_usage((stream.result or {}).get("usage") if stream is not None else None)
            partial = ((stream.result or {}).get("response") or "") if stream is not None else ""
            _watch_finish(rid, "error", "(timed out)", time.time() - start)
            raise _print_timeout_error(
                timeout_s, partial, resumable=bool(stream is not None and stream.conv_id)
            )
        if proc.returncode != 0:
            _watch_finish(rid, "error", f"(agy exited {proc.returncode})", time.time() - start)
            stderr_text = "".join(err_chunks)
            lost = _lost_conversation_error(stderr_text, pinned_conv)
            if lost is not None:
                raise lost
            raise RuntimeError(
                _with_quota_note(
                    f"agy exited {proc.returncode}\nstderr: {stderr_text[-1000:]}",
                    f"{stderr_text}\n{''.join(_out)[-2000:]}",
                    model,
                )
            )
        if reason in _FINISHED_EARLY_REASONS:
            # Same cut-short-but-exit-0 turn as _run_agy (a timeout was handled above).
            if stream is not None and stream.conv_id:
                _record_conv_id(workspace, stream.conv_id)
            stats.note_usage((stream.result or {}).get("usage") if stream is not None else None)
            partial = ((stream.result or {}).get("response") or "") if stream is not None else ""
            _watch_finish(rid, "error", f"(ended early: {reason})", time.time() - start)
            raise _finished_early_error(reason, partial, "".join(err_chunks), model)
        if reason:
            log.warning("agy reported finished_reason=%s; returning its answer", reason)

        # The stream's terminal `result` event is the answer, and its conversation_id
        # is agy naming its own conversation — record it so a later continue pins to
        # this thread (the same guarantee the non-watched path gained on 1.1.8).
        if stream is not None:
            if stream.conv_id:
                _record_conv_id(workspace, stream.conv_id)
            if stream.result is not None:
                stats.note_usage(stream.result.get("usage"))  # as _run_agy does
                if schema is not None:
                    try:
                        answer = _structured_answer(stream.result, stream.conv_id or "")
                    except RuntimeError:
                        _watch_finish(rid, "error", "(no structured output)", time.time() - start)
                        raise
                    _watch_finish(rid, "done", answer, time.time() - start)
                    return answer
                answer = (stream.result.get("response") or "").strip()
                status = stream.result.get("status")
                if answer:
                    if status and status != "SUCCESS":
                        log.warning("agy reported status=%s but returned an answer", status)
                    _watch_finish(rid, "done", answer, time.time() - start)
                    return answer
                if status and status != "SUCCESS":
                    _watch_finish(rid, "error", f"(agy status {status})", time.time() - start)
                    raise RuntimeError(
                        f"agy reported status={status} with no response "
                        f"(conversation {stream.conv_id or 'unknown'})."
                        + (f"\nstderr: {''.join(err_chunks)[-1000:]}" if err_chunks else "")
                    )
            # No usable result event (agy ignored the flag, or died mid-stream):
            # fall through to the transcript scrape below, exactly as older agy does.

        if schema is not None:
            # The transcript scrape below can only ever produce prose, so a schema
            # run that reaches here has nothing to honour its contract with.
            _watch_finish(rid, "error", "(no structured output)", time.time() - start)
            raise RuntimeError(
                "agy produced no structured result object for a --json-schema run "
                "(it fell back to plain text). The schema contract cannot be met, and "
                "returning prose to a caller that asked for a shape would fail at their "
                "end instead of here."
            )

        resolved_conv = (
            pinned_conv or (stream.conv_id if stream else None) or (feed.conv if feed else None)
        )
        deadline = time.time() + _RESPONSE_POLL_DEADLINE_S
        while True:
            try:
                answer = _resolve_and_read(resolved_conv, workspace, start)
                break
            except RuntimeError as exc:
                if time.time() >= deadline:
                    _watch_finish(rid, "error", "(no answer found)", time.time() - start)
                    # Same exit-0-with-no-answer case as _run_agy: agy's stderr
                    # carries the real cause (e.g. a 1.1.3 permission soft-deny),
                    # and err_chunks is already drained here — fold it in rather
                    # than raising a bare scrape failure that reads as a bridge bug.
                    stderr_tail = "".join(err_chunks).strip()
                    if stderr_tail:
                        raise RuntimeError(
                            f"{exc}\nagy exited 0 but produced no answer — "
                            f"stderr: {stderr_tail[-1000:]}"
                        ) from exc
                    raise
                time.sleep(_RESPONSE_POLL_INTERVAL_S)
        _watch_finish(rid, "done", answer, time.time() - start)
        return answer


def _run_agy_image_watched(
    wrapped_prompt: str, target: str, workspace: str, timeout_s: int, display_prompt: str
) -> str:
    """Generate an image with a live watch window that also displays the result.

    EXPERIMENTAL. Runs agy headless, streams its steps to the Agent Intern window,
    finalises the generated image (extension corrected to the real bytes), shows
    it in the window, and returns the same string as antigravity_image. `display_prompt`
    is the user's original prompt, shown as the window title (not the wrapped
    save-path instructions that actually go to agy).
    """
    use_stream = supports_json_output()
    args, _ = _build_agy_args(
        wrapped_prompt,
        workspace,
        False,
        timeout_s,
        output_format="stream-json" if use_stream else None,
    )

    with _AGY_LOCK:
        start = time.time()
        title = display_prompt.strip().splitlines()[0] if display_prompt.strip() else "image"
        if len(title) > 200:
            title = title[:200].rsplit(" ", 1)[0] + "…"
        rid = _watch_begin(
            title, start, timeout_s, prompt=display_prompt, model=_agy_settings_model() or ""
        )
        stream = _StreamWatch(rid, start) if use_stream else None
        feed = None if use_stream else _WatchFeed(None, start, rid)
        try:
            port = _ensure_watch_server()
            _open_watch_window(_watch_url(port, rid), rid)
        except Exception:  # noqa: BLE001 - viewer is best-effort
            pass

        proc = proc_tree.popen(
            args,
            cwd=workspace,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            **_TEXT,
            bufsize=1,  # line-buffered: stream-json events are consumed as they land
            **_spawn_kwargs(),
        )
        # Drain both pipes so a chatty agy can't fill the pipe buffer and hang (see
        # _drain_pipe); with stream-json the stdout drain also parses the live events.
        if stream is not None:
            out_t, _out = _pump_pipe(proc.stdout, stream.feed_line)
        else:
            out_t, _out = _drain_pipe(proc.stdout)
        err_t, _err = _drain_pipe(proc.stderr)
        hard_deadline = start + timeout_s + 30
        while proc.poll() is None:
            if time.time() > hard_deadline:
                proc_tree.kill_tree(proc)  # the grandchild must die too — see proc_tree
                stats.note_flag("timeout")
                _watch_finish(rid, "error", "(timed out)", time.time() - start)
                raise RuntimeError(f"agy timed out after {timeout_s + 30}s (image/watch)")
            if feed is not None:
                feed.pump()
            time.sleep(_PROGRESS_POLL_INTERVAL_S)
        if feed is not None:
            feed.pump()
        out_t.join(timeout=5)
        err_t.join(timeout=5)

        # agy's reply names where it saved the image; _finalize_image uses it as a
        # candidate path. Prefer the stream's result, then the transcript. Either may
        # fail even though the image WAS written, so never lose a produced image to a
        # read hiccup (mirrors antigravity_image).
        agy_text = None
        agy_error = None
        if stream is not None and stream.conv_id:
            _record_conv_id(workspace, stream.conv_id)
        if stream is not None and stream.result is not None:
            agy_text = (stream.result.get("response") or "").strip() or None
        if agy_text is None:
            try:
                agy_text = _resolve_and_read(
                    (stream.conv_id if stream else None) or (feed.conv if feed else None),
                    workspace,
                    start,
                )
            except RuntimeError as e:
                agy_error = e

        try:
            final_path, fmt, size = _finalize_image(target, agy_text, start)
        except RuntimeError as fin_err:
            _watch_finish(rid, "error", f"no image produced: {fin_err}", time.time() - start)
            if _print_timed_out("".join(_err)):
                # No image AND agy cut the turn at --print-timeout (exit 3 on 1.5.0+,
                # 0 before): the timeout is the cause, not a missing file.
                stats.note_flag("timeout")
                raise RuntimeError(f"{_print_timeout_error(timeout_s)} ({fin_err})") from fin_err
            if agy_error is not None:
                raise RuntimeError(f"{fin_err} (agy also failed: {agy_error})") from agy_error
            raise

        _watch_set_image(rid, final_path)
        caption = f"Saved to {final_path}\nformat={fmt} · {size} bytes"
        _watch_finish(rid, "done", caption, time.time() - start)
        return f"{final_path}\nformat={fmt}  size={size} bytes"


# ------------------------------------------------------------ per-backend tools
# Each backend's MCP tools live in <backend>_tools.py and register on `mcp` as
# that module is imported, here, once everything they use from this module
# exists; importing them in this order keeps the tool order clients see.
if __name__ == "__main__":
    # Run as a script this module is __main__, and the tool modules' `import
    # server` would load a SECOND copy and register their tools on its `mcp`.
    sys.modules.setdefault("server", sys.modules[__name__])


# watch_server.py. server's own code calls some of these bare, and tests and
# swarm_watch reach the rest as server.<name>, so bind them all here. The one
# name watch_server REBINDS, _WATCH_SERVER, is left out: a copy made here would
# stay None after the server starts.
from watch_server import (  # noqa: E402, F401  (re-exported: see the comment above)
    _MAIN,
    _VIEWER_ALIVE_S,
    _WATCH_HTML,
    _WATCH_IDLE,
    _WATCH_LOCAL_HOSTS,
    _WATCH_LOCK,
    _WATCH_RUNS,
    _WATCH_TOKEN,
    _WATCH_WINDOW_SIZE,
    _chromium_app_browsers,
    _ensure_watch_server,
    _open_watch_window,
    _StreamWatch,
    _subagent_line,
    _tool_line,
    _watch_append,
    _watch_authorized,
    _watch_begin,
    _watch_events,
    _watch_evict_locked,
    _watch_finish,
    _watch_html,
    _watch_image_allowed,
    _watch_line,
    _watch_mark_poll,
    _watch_set_image,
    _watch_snapshot,
    _watch_state,
    _watch_url,
    _watch_viewer_live,
    _WatchFeed,
)

# Import order is registration order, which is the tool order clients see.
# isort: off
import antigravity_tools  # noqa: E402
import swarm_tools  # noqa: E402
import codex_tools  # noqa: E402
import copilot_tools  # noqa: E402
import cursor_tools  # noqa: E402
import claude_tools  # noqa: E402
import grok_tools  # noqa: E402
import kimi_tools  # noqa: E402
import opencode_tools  # noqa: E402
import muse_tools  # noqa: E402
import stats_tools  # noqa: E402
# isort: on

_TOOL_MODULES = (
    antigravity_tools,
    swarm_tools,
    codex_tools,
    copilot_tools,
    cursor_tools,
    claude_tools,
    grok_tools,
    kimi_tools,
    opencode_tools,
    muse_tools,
    stats_tools,
)


def _dropped_tools(enabled: tuple[str, ...]) -> list[str]:
    """The tools to drop when only the `enabled` backends are on: every other
    backend's, plus the swarm tools when no backend left on can be a swarm worker.

    A module's tools are the public names in its __all__; the rest are helpers.
    """
    modules = {m.__name__.removesuffix("_tools"): m for m in _TOOL_MODULES}
    off = [b for b in BACKENDS if b not in enabled]
    if not _SWARM_BACKENDS.intersection(enabled):
        off.append("swarm")
    return [n for b in off for n in modules[b].__all__ if not n.startswith("_")]


# AGENT_INTERN_BACKENDS: a backend left off costs no context. Its module stays
# imported, so swarm.py and server.<name> still reach its code.
for _name in _dropped_tools(ENABLED_BACKENDS):
    # fastmcp 3 deprecates mcp.remove_tool for the provider's; 2.x has only mcp's.
    getattr(mcp, "local_provider", mcp).remove_tool(_name)

# Usage statistics (stats.py): one middleware records every delegated call, so no backend
# needs code of its own. AGENT_INTERN_NO_STATS=1 leaves it off; if it cannot be set up,
# agent_stats says so instead of showing an empty table.
stats_tools.install(mcp)


def __getattr__(name: str):
    """`server.<name>` for what moved to a tool module, so tests, swarm.py and
    anything else written against server keep reaching it here."""
    for mod in _TOOL_MODULES:
        if name in mod.__all__:
            return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


# The first argument that makes `agent-intern` a terminal command instead of the
# stdio server. Anything else, including no argument at all, runs the server exactly
# as before: an MCP host config that passes an unrelated argument must keep working.
_CLI_COMMANDS = frozenset({"doctor", "rules", "help", "--help", "-h"})
_VERSION_FLAGS = frozenset({"--version", "-V"})


def main(argv: Optional[list[str]] = None) -> None:
    """Console entry point (also `python server.py`).

    Exposed as the `agent-intern` script so the bridge can be launched with
    `uvx agent-intern` (isolated, always-latest) instead of a hardcoded path.

    `agent-intern --version` and `agent-intern doctor` are terminal commands; they
    print to stdout and exit. Only they write there: the server path below never
    does, since stdout is its JSON-RPC channel.
    """
    args = sys.argv[1:] if argv is None else argv
    if args and args[0] in _VERSION_FLAGS:
        print(f"agent-intern {__version__}")
        return
    if args and args[0] in _CLI_COMMANDS:
        import doctor  # only the terminal commands pay for it

        sys.exit(doctor.cli(args))
    _configure_logging()
    _startup_checks()
    # An agent still running when the host goes away would otherwise run on to its
    # timeout, and a worker thread blocked on it would hold up the interpreter's exit.
    atexit.register(proc_tree.kill_all)
    try:
        mcp.run()
    finally:
        n = proc_tree.kill_all()
        if n:
            log.info("server stopping; killed %d agent process tree(s)", n)


if __name__ == "__main__":
    main()
