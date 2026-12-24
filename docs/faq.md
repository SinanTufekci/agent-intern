# FAQ

<sub>[← back to the README](../README.md) · [all docs](README.md)</sub>

## FAQ

<details>
<summary><b>Is this against Google's / OpenAI's / GitHub's / Cursor's / Anthropic's Terms of Service?</b></summary>

It runs the **official `agy`, `codex`, `copilot`, `cursor-agent`, `opencode` and `claude` CLIs under
your own logins** (and the experimental `grok`, `kimi` and `muse`) — no private APIs, no token theft, no quota
abuse. It just bridges what the CLIs already do. That said, the terms of each provider you use apply
(Google AI Pro / Antigravity, OpenAI / Codex, GitHub Copilot, Cursor, Anthropic / Claude Code,
opencode and the model provider behind it), and you're responsible for staying within them.
</details>

<details>
<summary><b>Do I need all nine CLIs?</b></summary>

No. Each backend is independent — install only the CLI(s) you want. The tools for a missing backend
report "not found" via their `*_status` tool (`antigravity_status` / `codex_status` /
`copilot_status` / `cursor_status` / `opencode_status` / `claude_status` / `grok_status` /
`kimi_status` / `muse_status`) and never
crash the server. If you hold no subscriptions at all, opencode is the one that still answers.
</details>

<details>
<summary><b>Claude never suggests delegating — can I make it offer on its own?</b></summary>

It does now, by default. The server ships an `instructions` block that Claude Code loads with the
tool list, and as of **0.29.0** that block tells it to **offer delegation in one line before
starting** a task that fits — bulk mechanical work, a job that splits into independent parallel
subtasks, or a second opinion on a risky diff — and to ask rather than just spend your quota.
It's also told to ask **once per task, not once per turn**, and to drop it if you decline, because a
suggestion on every task is nagging rather than help.

MCP instructions are guidance, though, not a rule the harness enforces — so if you want it *reliably*
proactive, put it where Claude Code treats it as an instruction. Add this to your project or global
`CLAUDE.md`:

```markdown
## Delegating to sub-agents

The agent-intern MCP server (listed as `intern` when installed through the plugin) bridges Antigravity/Gemini, Codex, Copilot, Cursor and opencode as sub-agents
running on my own subscriptions. Before starting bulk mechanical work (a rename across many
files, boilerplate, a first-pass port), or anything that splits into independent parallel
subtasks, propose delegating it in one line and wait for my answer — e.g. "this is 6
independent files, shall I farm it out to Gemini in parallel?". Pass `workspace` = the repo
root. Don't propose it for small tasks or work that needs our conversation's context.
```

Turn it the other way — "never delegate without me asking first" — and that works too: the same
file, the opposite sentence.
</details>

<details>
<summary><b>Which backend should I use — and which one do I start with?</b></summary>

**Starting out?** Take whichever subscription you already pay for: Google AI Pro → Antigravity, a
ChatGPT plan → Codex, GitHub Copilot → Copilot, Cursor → Cursor. **Nothing at all?** Install opencode;
its free models need no account. Run the backend's `*_status` tool
first: it spends no quota and tells you what's missing. Then, per job:

Use **Antigravity** for fast, cheap tool-calling, quick answers, and **image generation** (it's the
only backend with an image model) — and it now lets you **pick the model** too (agy's `--model`). Use
**Codex** for heavier reasoning, real code/repo work, or when you want a **real, enforced
`workspace-write` sandbox**. Use **Copilot** for agentic coding on your GitHub Copilot plan, or as a
second coding opinion alongside Codex — noting its sandbox is **best-effort**, not enforced. Use
**Cursor** for agentic coding on a Cursor plan, or when you want the **widest model menu** —
GPT, Claude, Grok, and Composer, all via `model` — noting its sandbox is **agent-enforced**, like
Copilot's. Use **opencode** when you have no subscription, when you want a model family none of the
others cover, or to spare a paid quota — its free models answer with zero
credentials, and its sandbox behaves the same on every OS. Use **Claude Code** (`claude_ask`) when
your host *isn't* Claude Code and you want Claude's judgment on your own Claude plan: inside Claude
Code it is hidden, since delegating to yourself spends the same quota twice. Its `workspace-write`
confines file edits to the workspace and runs no shell, so it can't run tests or builds, and no mode
is an OS boundary for edits.

**Grok**, **Kimi** and **Muse** are [experimental and unverified](backends.md#experimental-backends) —
reach for them to help verify them, or if they're the subscription you actually have. Grok is the more
capable of the first two here: real OS sandbox (Linux/macOS), watch mode, and swarm support. Kimi has
no sandbox and no swarm/watch yet. Muse's whole pipeline is verified through its offline echo
provider, but no real model has answered yet.

All of them let you choose a `model` (Kimi and Muse pass it through without validating it); in a swarm
you can mix eight of the nine (everything but Kimi). See
[The backends at a glance](backends.md#the-backends-at-a-glance).
</details>

<details>
<summary><b>Will it break when agy updates?</b></summary>

Less likely now. As of **agy 1.0.15** the bridge prefers agy's **stdout** on the happy path (1.0.15
fixed the print-mode stdout bug on Windows — `-p` now writes the clean answer there), which removes
its dependence on agy's **undocumented transcript schema** for normal runs. It still falls back to
reading the JSONL transcript, or the SQLite `.db` agy dual-writes, when stdout is empty (older agy,
non-Windows, or `--sandbox` runs) — so a schema change would only bite that fallback path. Re-verified
working on **1.0.15** (stdout answer clean under tool use; transcript/`.db` fallback intact; live ask
round-trip + `antigravity_status` diagnostics pass). Still, if you rely on the fallback, pin a
known-good `agy` version.
</details>

<details>
<summary><b>Which model does Antigravity use — can I pick it?</b></summary>

Yes. Pass `model` to `antigravity_ask`/`antigravity_continue` (or per task in `agent_swarm`) — it maps
to agy's `--model`, taking any slug from `agy models` (e.g. `"gemini-4-neon-high"`,
`"gemini-4-hydrogen-low"`). Omit it to use the `"model"` field in agy's `settings.json`; with none
set, agy 1.6.4 picks **`gemini-4-neon-high`** (checked live in a clean home directory; 1.5.20 did
too, and 1.4.12 to 1.5.1 picked Gemini 4 Argon (Medium)).

**agy 1.1.5 renamed every model**, replacing the old human labels (`"Gemini 3.1 Pro (High)"`) with
stable slugs (`gemini-3.1-pro-high`) — the old form is no longer accepted, so pass slugs. **The
default has since moved four times**: 1.1.6 added the `gemini-3.6-flash` family and took it, the
`gemini-3.7-flash` family arrived by 1.1.16 and took it in turn, and **1.1.25 added
`gemini-3.8-flash` and moved the default onto that** (verified through the bridge: a call passing no
`model` answers as Gemini 3.8 Flash). The same release also **dropped the whole `gemini-3.5-flash`
family, which no changelog entry mentions** — a 3.5 slug from older docs is now rejected up front.
**By 1.3.5 the catalog shrank again, and again no changelog entry says so:** the 3.7 and 3.6 Flash
families, Gemini 3.1 Pro, `claude-sonnet-4-6` and `claude-opus-4-6-thinking` are gone, and Claude
Opus 5.5 and Sonnet 5.5 arrived. **By 1.4.12 the `gemini-4-argon` family had arrived and agy's own
default moved onto it.** **By 1.5.8 a `gemini-4-hydrogen` family (`low|medium|high|xhigh`) and
`gemini-pro-orchestrator-g1-pro` ("Orchestrator (Argon)") had arrived.** Hydrogen answered through the
bridge on an AI Pro login (`--model gemini-4-hydrogen` and `gemini-4-hydrogen-high`, and a two-worker
swarm); the orchestrator slug is listed but was not called. **By 1.5.20 the `gemini-4-neon`
(`low|medium|high|xhigh`) and `gemini-4-carbon` (`low|medium|high`) families had arrived, agy's own
default moved onto Gemini 4 Neon (High), and `gemini-pro-orchestrator-g1-pro` was renamed
`gemini-pro-orchestrator-argon`**, beside a new `gemini-pro-orchestrator-neon` and a bare
`gemini-pro-orchestrator` ("Orchestrator (Carbon)"). A name copied from older docs, such as the
`-g1-pro` slug, is now rejected up front. **By 1.6.4 a `gemini-helium` family
(`low|medium|high|xhigh`, no `4` in the slug) had arrived, and `gemini-4-argon`, `gemini-3.8-flash`,
`gemini-pro-orchestrator-argon` and `gpt-oss-120b` were gone**, none of it in the changelog. Helium
and the orchestrator slugs were not called. The full list, read from `agy models` on 1.6.4 with an
AI Pro login: `gemini-4-neon-low|medium|high|xhigh`, `gemini-4-carbon-low|medium|high`,
`gemini-helium-low|medium|high|xhigh`, `gemini-4-hydrogen-low|medium|high|xhigh`,
`gemini-pro-orchestrator`, `gemini-pro-orchestrator-neon`, `claude-opus-5-5-low|medium|high`,
`claude-sonnet-5-5-low|medium|high`.
Note the slug bakes in the reasoning effort, which is why each family appears once per level.

Quota is counted per family, and `antigravity_status` shows each one agy's `/usage` lists. On agy
1.6.4 with an AI Pro login that is two, Gemini Models and Claude and GPT models; 1.4.12 also listed
Gemini 4 Argon on its own. When a call fails on quota, the error
lists every family's quota and names a model from one that still has some, so retrying with that
`model` usually works. agy self-updates in
the background, so treat any list written down here — this one included — as a snapshot; `agy models`
and `antigravity_status` are the live answer.

agy 1.0.5 added `--model`, but through ~1.0.14 switching to a different model in `-p` **hung** the
call, so earlier bridge versions stayed single-model. **Re-verified on agy 1.0.16 that the hang is
fixed** — a Claude model answers as Anthropic Claude, a Gemini model as Gemini, each in seconds. One
caveat the bridge handles for you: agy **silently ignores an unknown model** (it falls back to the
default with no error), so the bridge validates your slug against `agy models` and rejects a typo up
front. (That validation is also what agy 1.1.11 broke, by making `agy models` print
`<slug>\t<human label>` instead of a bare slug — see [Status & caveats](status.md#status--caveats). Fixed as
of bridge 0.24.0; on 0.23.x with agy 1.1.11+, pass no `model` at all.)
</details>

<details>
<summary><b>An Antigravity call timed out. Is the work lost, and how long should I allow?</b></summary>

**The work is not lost.** When `timeout_s` runs out, agy stops the turn and the bridge reports it as
an error rather than passing a cut answer off as a whole one. A turn that does several steps, and web
research above all, is mostly tool calls (searches, page fetches, commands), so agy is often stopped
before it has written *any* of its answer, and nothing comes back with the error (seen on agy 1.5.20:
a research turn cut at 45 s returned an empty answer after three searches and a fetch). The
conversation is saved for that workspace, though, and everything the tools returned is in it. Call
`antigravity_continue` with the same workspace and a prompt such as *"Stop using tools and answer from
what you have gathered so far"*: in the same check it answered in 40 s from those search and fetch
results, without another tool call. The error message says the same. (An image call or a swarm
worker has no such follow-up: raise `timeout_s` or split the task.)

**How long to allow.** `antigravity_ask` and `antigravity_continue` default to **600 s** since
0.41.0 (180 s before). A short question answers in well under a minute, but a turn that searches,
opens pages or runs commands repeats a think-then-act step many times, and each step re-reads the
growing context. Three things make it longer:

- **Effort.** The level is part of the model name (`gemini-4-neon-high`, `-xhigh`). A higher level
  thinks longer at *every* step, so on multi-step work the gap adds up; use `xhigh` where the
  reasoning needs it, not for fetching.
- **Open-ended research.** agy has no step or page limit flag (none in `agy --help` on 1.5.20), so
  put the bound in the prompt: *"open at most 6 pages"*, *"use at most 3 searches"*.
- **Big asks.** Split them, or run the parts in parallel with `agent_swarm`.

`agent_stats` shows each backend's average, p50 and p90 call time from your own calls; a p90 close
to your `timeout_s` means calls are being cut.
</details>

<details>
<summary><b>Can it generate images?</b></summary>

**Yes — that's the `antigravity_image` tool**, on the Antigravity backend. agy's print mode generates
real images on your AI Pro quota; `antigravity_image` drives it, saves the file to a path you choose
(or a timestamped default in your workspace), fixes the extension to match the real bytes (agy picks
JPEG or PNG itself), and returns the path. Verified on **agy 1.0.9 / Windows**. Codex has no image
model — it's a coding agent.
</details>

<details>
<summary><b>Does it cost extra money?</b></summary>

No. It uses the **same quota you already pay for** — AI Pro for Antigravity, your Codex plan for
Codex, your GitHub Copilot plan for Copilot, your Cursor plan for Cursor. opencode's free models cost
nothing at all; if you point opencode at your own provider key, that provider bills you as usual. The
smoke test spends a negligible amount.
</details>

<details>
<summary><b>Does it stream responses?</b></summary>

The final answer is request/response — the CLIs return it all at once, so the tools return when the
agent finishes (each call typically takes 10–30 s; Copilot's reasoning models can run longer). If you
want to *watch* the agent work as it goes,
pass **`watch=true`** to any single-prompt tool: it opens the **Agent Intern** browser window and
live-streams the agent's steps — see [Watch mode](watch-and-swarm.md#watch-mode). It's coarse (a handful of steps, not
token-by-token), and the returned value is identical to the non-watch call.
</details>

<details>
<summary><b>Can I run several calls at once?</b></summary>

The **single-agent** tools are **serialized** inside the server: agy rewrites `last_conversations.json`
on every call, so concurrent runs sharing one state dir would race and could return the wrong
conversation. A `threading.Lock` makes extra requests queue rather than race. (On agy 1.1.8+ the
bridge also records the `conversation_id` agy reports for each run and prefers it when pinning a
continue, so that resolution no longer depends on the shared file — but the lock stays, since agy's
state dir is still shared and a fresh server process starts with nothing recorded.)

For real parallelism use **[`agent_swarm`](watch-and-swarm.md#swarm)** — each agy worker runs in its own isolated state
dir (and Codex/Copilot/Cursor workers need none), so they don't race and the lock isn't needed (~2.8×
at 3 workers). That's the supported way to run many calls at once, across any backend.

The isolated state dir is a redirected `HOME`. On **macOS** the login keychain is resolved through
`$HOME`, so since 0.40.1 each isolated HOME links your real `~/Library/Keychains` in, and the workers
keep seeing agy's stored credentials and run in parallel. If agy still can't sign in there, the
workers fall back to running **serialized** in your real HOME — correct, but without the speedup.
Windows is unaffected (Credential Manager is HOME-independent). See the
[swarm auth note](status.md#status--caveats).
</details>
