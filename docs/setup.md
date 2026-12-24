# Setup & requirements

<sub>[← back to the README](../README.md) · [all docs](README.md)</sub>

Every install path, per-backend prerequisites, and the `*_BIN` overrides for CLIs that aren't reliably on `PATH`.

## Set up

**Prerequisites — install whichever backend(s) you want, and sign in once each:**

- **Antigravity:** install `agy` and sign in to Antigravity once (via the IDE or `agy -i`).
- **Codex:** install `codex` and run `codex login` once (ChatGPT account or API key).
- **Copilot:** install `copilot` (`npm i -g @github/copilot`, or `winget install GitHub.Copilot`)
  and run `copilot` then `/login` once (or set a `COPILOT_GITHUB_TOKEN`/`GH_TOKEN` env var).
- **Cursor:** install `cursor-agent` as described at [cursor.com/cli](https://cursor.com/cli)
  (macOS/Linux: `curl https://cursor.com/install -fsSL | bash`) and run
  `cursor-agent login` once (or set a `CURSOR_API_KEY` env var).
- **opencode:** install `opencode` (`npm i -g @opencode/cli` for 2.x; 1.x, `npm i -g opencode-ai`,
  still works). **That's it** — its free `opencode/*`
  models answer with no account. Run `opencode auth login` only if you want to point it at your own
  Anthropic/OpenAI/… key.
- **Claude Code** *(for hosts other than Claude Code)*: install
  [Claude Code](https://claude.com/claude-code) (2.1.259 or newer), then run `claude auth login`
  once, or set `ANTHROPIC_API_KEY`. Inside Claude Code itself these tools stay hidden.

You don't need all nine — the tools for a missing CLI simply report "not found" via their `*_status`
tool. To check what's installed and signed in, run `uvx agent-intern doctor` (see
[Check your setup](#check-your-setup)). If you have no subscriptions at all, start with opencode. To leave the ones you don't use out of
Claude's context, see [Load only the backends you use](#load-only-the-backends-you-use).

### Check your setup

```bash
uvx agent-intern doctor
```

`doctor` does what the plugin's `/agent-intern:doctor` skill does, in any host or in a plain
terminal. It runs the same checks as the `*_status` tools for every backend that
[`AGENT_INTERN_BACKENDS`](#load-only-the-backends-you-use) leaves on, and shows each backend as
`ready`, `warning` or `unusable` with the next step to fix it. Backends whose CLI isn't installed
are listed apart, in one line, so the ones that need attention stand out; with nothing installed it
lists the install steps and points at opencode as the quickest start (`--verbose` shows the install
steps in any case). It spends no quota. In `--json` nothing changes: a missing CLI is still `unusable`.

| Flag | What it does |
|---|---|
| `-v`, `--verbose` | show every check, not just the summary line per backend |
| `--json` | print the result as JSON, for scripts |

The exit code is **0** when at least one backend is usable, **1** when none is, and **2** on a usage
error. `uvx agent-intern --version` (or `-V`) prints the bridge version. Your home
directory shows as `~`, e-mail addresses as `<email>` and API keys with a known prefix as `<key>`;
still read the output before you post it in a public issue.

### Give a host the routing guide

```bash
uvx agent-intern rules
```

Prints the routing guide: the text the server sends as MCP instructions, for the backends that
[`AGENT_INTERN_BACKENDS`](#load-only-the-backends-you-use) leaves on, as UTF-8. One difference: the
server leaves the `claude` backend out when its host is Claude Code (`CLAUDECODE=1`), but `rules`
writes a file for other hosts, which do have the `claude_*` tools, so it always includes the `claude`
section (unless `AGENT_INTERN_BACKENDS` leaves `claude` out). Run from any shell, inside Claude Code
or not, it prints the same guide. Some
hosts never show MCP instructions to their model, so a host's model doesn't learn when to reach for
which tool unless you put the guide where that host reads its rules:

```bash
uvx agent-intern rules > AGENTS.md
```

or append it to an existing `AGENTS.md`. That one file is read by agy, Copilot CLI, Cursor CLI and
opencode. If your shell redirects as UTF-16 (Windows PowerShell 5 does), write the file with an
explicit UTF-8 encoding instead.

What each host does with the guide on its own, and which rules files it reads (measured on
2026-11-09 with planted markers in one workspace; home-level rules files weren't tested):

| Host | Does the model get the guide? | Rules files it reads |
|---|---|---|
| Claude Code 2.1.319 | Yes, whole: it is about 3.4 KB, and Claude Code cuts at 4,096 characters. It doesn't need `rules`. | `CLAUDE.md` only |
| Cursor CLI 2026.11.05 | Yes (with `--approve-mcps`). | `.cursor/rules`, `CLAUDE.md`, `AGENTS.md` |
| Copilot CLI 1.0.105 | Only with `--allow-all-mcp-server-instructions`. | `.github/copilot-instructions.md`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md` |
| agy 1.5.3 | No instructions, and MCP tools are listed by name only. | `AGENTS.md`, `GEMINI.md` |
| opencode 2.2.5 | Unconfirmed: the source forwards them, three runs on a free model said the model had none. | `AGENTS.md` only |

When the guide doesn't arrive, write it into `AGENTS.md` as above, or name the tool in your prompt
(*"use opencode_ask to review this diff"*).

### Recommended — the Claude Code plugin

This repo is also a Claude Code plugin marketplace. The plugin registers the same server (through
`uvx agent-intern==<version>`, pinned to the plugin's own release) and adds four skills:
`/agent-intern:second-opinion`, `/agent-intern:image`, `/agent-intern:doctor` and `/agent-intern:stats`.

```bash
claude plugin marketplace add SinanTufekci/agent-intern
claude plugin install agent-intern@agent-intern
```

Inside a session, `/plugin marketplace add SinanTufekci/agent-intern` then
`/plugin install agent-intern@agent-intern` does the same. The plugin's tools are namespaced
`mcp__plugin_agent-intern_intern__*`. Use the plugin **or** one of the registrations below, not
both, since both would give Claude every tool twice. Because the server is pinned, a new release
reaches you through the plugin: `/plugin update agent-intern@agent-intern` (or
`claude plugin update agent-intern@agent-intern` in a terminal) brings the new skills and the
matching server version, then restart Claude Code. `uvx agent-intern@latest` does not move a
plugin install; the update notice names the plugin command too.

### Approving the tools in Claude Code

Claude Code asks before each MCP tool runs. To stop it asking for the free checks, allow them by full
name in `permissions.allow` of `~/.claude/settings.json`. The name is `mcp__<server>__<tool>`, and the
server is `plugin_agent-intern_intern` with the plugin or `agent-intern` with `claude mcp add`:

```json
{
  "permissions": {
    "allow": [
      "mcp__plugin_agent-intern_intern__opencode_status",
      "mcp__plugin_agent-intern_intern__codex_status",
      "mcp__agent-intern__opencode_status",
      "mcp__agent-intern__codex_status"
    ]
  }
}
```

Keep only the two lines for the way you installed it, and add the `*_status` tool of each backend you
use. Leave `*_ask`, `*_continue` and the swarm tools on the prompt: they spend your quota and run an
agent. `mcp__<server>__*` allows every tool of that server, the paid ones too (rules for MCP tools take no
`(...)` part; Claude Code skips such a rule). See Claude Code's
[permissions page](https://code.claude.com/docs/en/permissions) for the full syntax.

### No plugin — register the server yourself, you control updates

With [`uv`](https://docs.astral.sh/uv/) installed, register the bridge straight from
[PyPI](https://pypi.org/project/agent-intern/) — no path to hardcode, no `git pull` to remember:

```bash
claude mcp add -s user agent-intern -- uvx agent-intern
```

That writes the same entry you would otherwise add by hand under `mcpServers` in `~/.claude.json`:

```json
"agent-intern": {
  "command": "uvx",
  "args": ["agent-intern"]
}
```

**How updates reach you.** A plain `uvx agent-intern` is *not* pinned: uv looks for a newer release
every time the host starts the server, using its cached copy of PyPI's index, which PyPI lets it keep
for 10 minutes. So restart your host after a release and you are on it, unasked (ten minutes after the
release at the latest). A server that is already running never changes under you; only a restart loads
the new code. This was checked with uv 0.10.6: a release published inside the 10-minute window was
not picked up until the window ran out, and `uvx agent-intern@latest` skipped the wait.

You are told when there's a newer release: any `*_status` call reports it with a link to its release
notes, and the host model is instructed to pass that on. (There's a startup check too, but it writes
to stderr — that only reaches your MCP logs, not you.) The check is one GET to PyPI, remembered for 6
hours; `AGENT_INTERN_NO_UPDATE_CHECK=1` turns it off
([details](security.md#what-the-bridge-does-on-its-own)). To load a release right now, refresh uv's view
of the index and restart the host; `--version` makes it print and exit instead of starting a server:

```bash
uvx agent-intern@latest --version
```

> [!IMPORTANT]
> The bridge runs [unsandboxed code](security.md#security), and a plain `uvx agent-intern` runs
> whatever PyPI calls newest on each launch. If you want to decide when an update lands, **pin the
> version** and change the number yourself when you choose to upgrade:
>
> ```bash
> claude mcp add -s user agent-intern -- uvx agent-intern==0.38.0
> ```
>
> A pinned install never changes on its own, and the update notice still tells you when to look.

### Antigravity (the `agy` CLI)

The same server runs in Antigravity. Register it with one command; `agy` writes
`~/.gemini/config/mcp_config.json` for you, so there is nothing to hand-edit:

```bash
agy mcp add agent-intern uvx agent-intern
```

All 33 tools load under their bare names (`antigravity_ask`, `claude_ask`, …) with no prefix (verified on
agy 1.5.20), and every `agy` run picks the registration up with no restart (verified on agy 1.5.1).

```bash
# load only some backends (see "Load only the backends you use" below)
agy mcp add --env AGENT_INTERN_BACKENDS=opencode,antigravity agent-intern uvx agent-intern

agy mcp remove agent-intern     # take it out again
```

Three things differ from Claude Code:

- **Headless `agy -p` auto-denies MCP tool calls.** Add one rule per tool, such as
  `mcp(agent-intern/opencode_status)`, to `permissions.allow` in
  `~/.gemini/antigravity-cli/settings.json` (keep the rules already there), or run `agy`
  interactively and approve each call. The `mcp(<server>/<tool>)` form is the one used for MCP grants in the
  automation skill that ships inside agy (`antigravity-cli/builtin/skills/automation/SKILL.md`, read on
  agy 1.5.11), and the server name is the one you gave `agy mcp add`. To try a rule without editing the
  file, `agy --settings '<json>'` takes settings.json keys for that session only, inline or as a file
  path: per-tool `mcp(<server>/opencode_status)` and `mcp(<server>/agent_swarm)` rules passed this way
  let a headless `agy -p` call both tools on agy 1.5.11 (the same rules in `settings.json` itself were not
  re-run). `{"permissions":{"allow":["mcp(*)"]}}` in the file let headless
  calls through too (verified on agy 1.5.3), but `mcp(*)` allows every MCP tool of every server you
  register, and that same skill file tells agents not to write it: prefer per-tool rules. Per-project
  permission files under `~/.gemini/config/projects/` outrank `settings.json`, according to agy's 1.0.12
  changelog as this project's notes record it (not re-checked against agy). `uvx agent-intern doctor` reads `settings.json` only and warns when it has no
  `mcp(agent-intern/…)` or `mcp(*)` rule; because of those project files, treat the warning as a hint
  to look, not as proof that calls are denied.
- **agy shows the model no server instructions**, and lists an MCP tool by name only. agy reads
  `AGENTS.md` and `GEMINI.md`: write the guide into one with `uvx agent-intern rules > AGENTS.md` (see
  [Give a host the routing guide](#give-a-host-the-routing-guide)), or name the tool in your prompt:
  *"use opencode_ask to review this diff"*.
- **There are no slash commands** (they belong to the Claude Code plugin). Run
  `uvx agent-intern doctor` instead.

Tested: `antigravity_ask` called from inside `agy` answers, with no lock or conversation clash with
the host. Not tested: `watch=true` under `agy`.

**The Antigravity IDE is not verified yet; the `agy` CLI path above is the one checked.** `agy mcp add`
writes only the CLI's list (`~/.gemini/config/mcp_config.json`); the IDE keeps its own MCP list, and
agent-intern has never been loaded from it, so there are no verified IDE steps to give. It is the same
stdio server, so nothing is known to fail there. If you try it, please
[open an issue](https://github.com/SinanTufekci/agent-intern/issues/new/choose) with what happened, and
this section will say what works.

> [!CAUTION]
> Don't paste the output of `agy mcp list` into an issue or a chat: it prints each registered
> server's full command line, including any API keys passed in it.

### GitHub Copilot CLI

The same command shape registers it; `copilot mcp add` writes `~/.copilot/mcp-config.json` for you
(with `tools: ["*"]`):

```bash
copilot mcp add agent-intern -- uvx agent-intern
```

Every tool loads, and `opencode_status` and `claude_status` were called (verified on copilot
1.0.105 / Windows against the 0.36 server, which had 32 tools, with the same command shape; the test launched the server
through Python rather than `uvx`). To try it without writing a file, pass the
server definition as JSON with `--additional-mcp-config '<json>'`.

Differences from Claude Code:

- **Tool names are `<server>-<tool>`**, e.g. `agent-intern-opencode_status`, not the bare names.
- **The server's routing guide reaches the model only with `--allow-all-mcp-server-instructions`.**
  Without it, it doesn't: pass the flag, write the guide into a file Copilot reads
  ([`uvx agent-intern rules > AGENTS.md`](#give-a-host-the-routing-guide)), or name the tool in your prompt
  (*"use opencode_ask to review this diff"*).
- Headless `copilot -p … -s` called the tool with no extra allow flag.
- There are no slash commands. Run `uvx agent-intern doctor` instead.

### Cursor CLI (`cursor-agent`)

Add the server to `.cursor/mcp.json` in your project, or to `~/.cursor/mcp.json` for every project:

```json
{
  "mcpServers": {
    "agent-intern": {
      "command": "uvx",
      "args": ["agent-intern"]
    }
  }
}
```

Every tool loads, the server's routing guide reaches the model, and `opencode_status` and
`claude_status` both passed (verified on cursor-agent 2026.11.05 / Windows against the 0.36 server, which had 32 tools). **Only the project file was tested**; `~/.cursor/mcp.json` follows Cursor's
documented format and wasn't run.

Differences from Claude Code:

- **Headless runs reject MCP calls unless the run has both `--approve-mcps` and `--force`.** After
  that, the approval persists per workspace. Interactive runs just ask. Be aware that `--force` also
  lets `cursor-agent` itself write files without asking.
- There are no slash commands. Run `uvx agent-intern doctor` instead.

Not tested: the Cursor IDE.

### opencode

The same command shape registers it. Without `--global` it writes `opencode.json` in the current
directory (your project):

```bash
opencode mcp add agent-intern -- uvx agent-intern
```

`--global` writes `~/.config/opencode/opencode.jsonc` instead; that wasn't run. To write the entry
by hand:

```json
{
  "mcp": {
    "servers": {
      "agent-intern": {
        "type": "local",
        "command": ["uvx", "agent-intern"]
      }
    }
  }
}
```

Every tool loads, and `opencode_status` and `claude_status` were called through Code Mode (verified
on opencode 2.2.5 / Windows against the 0.36 server, which had 32 tools, with a free model and the same command shape;
the test launched the server through Python rather than `uvx`).

Differences from Claude Code:

- **opencode 2.x doesn't expose MCP tools as separate tools.** The model reaches them through
  opencode's Code Mode `execute` tool, as `tools["agent-intern"].opencode_status()`. Any opencode
  policy that denies `execute` makes them unreachable (per opencode's docs).
- **Whether the server's routing guide reaches the model is unconfirmed:** opencode's source forwards
  it, but three runs on a free model said the model had none. opencode reads `AGENTS.md`: write the
  guide there ([`uvx agent-intern rules > AGENTS.md`](#give-a-host-the-routing-guide)), or name the tool in your prompt
  (*"use opencode_ask to review this diff"*).
- Headless `opencode run` called the tool with no extra approval.
- **Don't use `opencode mcp list` as a load check:** it printed "No MCP servers configured" while
  the server was loaded.
- There are no slash commands. Run `uvx agent-intern doctor` instead.

> [!NOTE]
> Any other stdio MCP host *should* work with the same `command` and `args`, but none has been
> tested yet.

### From source

Clone it instead if you want to hack on the bridge or pin a local copy:

```bash
git clone https://github.com/SinanTufekci/agent-intern.git
cd agent-intern
pip install -e .            # installs fastmcp within the supported range, and the `agent-intern` command
python server.py doctor     # spends no quota: shows which backends are installed and signed in
```

Register it with the absolute path to `server.py`, using the Python that has the dependencies (inside a
virtual environment, that environment's `python`):

```bash
claude mcp add -s user agent-intern -- python /absolute/path/to/server.py
```

Or write the entry by hand under `mcpServers` in `~/.claude.json`:

<table>
<tr><th>Windows</th><th>macOS / Linux</th></tr>
<tr><td>

```json
"agent-intern": {
  "command": "python",
  "args": ["C:\\path\\to\\server.py"]
}
```

</td><td>

```json
"agent-intern": {
  "command": "python3",
  "args": ["/path/to/server.py"]
}
```

</td></tr>
</table>

Optional: `python test_smoke.py` makes 4 real round-trips (ask, continue, image, swarm) through
Antigravity and prints four PASS lines. It spends a little of your own quota and takes about 30–60 s,
so run it by hand, never through pytest.

Restart Claude Code. **Twenty-nine tools** appear, each prefixed `mcp__agent-intern__`. (Three more,
the `claude_*` tools below, appear in every other host: **thirty-two** in all.)

- **Antigravity (5):** `antigravity_ask`, `antigravity_continue`, `antigravity_image`,
  `antigravity_image_swarm`, `antigravity_status`
- **Codex (3):** `codex_ask`, `codex_continue`, `codex_status`
- **Copilot (3):** `copilot_ask`, `copilot_continue`, `copilot_status`
- **Cursor (3):** `cursor_ask`, `cursor_continue`, `cursor_status`
- **Grok (3, experimental):** `grok_ask`, `grok_continue`, `grok_status`
- **opencode (3):** `opencode_ask`, `opencode_continue`, `opencode_status`
- **Claude Code (3, not in Claude Code itself):** `claude_ask`, `claude_continue`, `claude_status`
- **Muse (3, experimental):** `muse_ask`, `muse_continue`, `muse_status`
- **Kimi (3, experimental):** `kimi_ask`, `kimi_continue`, `kimi_status`
- **Shared (3):** `agent_swarm` — fans a list of tasks out across **eight** backends in one run
  (everything but Kimi); `preset_swarm` and `swarm_presets` — run and list the ready-made panels

The single-prompt tools of every backend but Kimi take a **`watch=true`** flag for the live browser
view ([Watch mode](watch-and-swarm.md#watch-mode)). Kimi has no watch mode yet.

> [!NOTE]
> **Your client learns how to use the bridge on its own.** The server ships MCP *instructions* — a
> short routing guide (when to reach for each tool, which backend to pick, and to pass `workspace` so
> the sub-agent has repo context) that a client like Claude Code injects into the model's context on
> connect, as an "MCP Server Instructions" block. So the host model knows how and when to drive these
> tools without you explaining them — you can just ask for the result.

> *"Use antigravity_ask to summarize the README of this repo in three bullets."* → Claude routes the
> prompt through the bridge, agy reads the file under the workspace root, and the answer comes back
> as a plain string. Swap in `codex_ask`, `copilot_ask`, or `cursor_ask` to have GPT, Copilot, or Cursor
do the same.

### Load only the backends you use

Every tool's description, and the routing guide, sit in the model's context in every session: about
14,200 tokens for all 33 tools (about 13,000 for the 30 inside Claude Code, which hides the three
Claude Code tools). List the backends you use in **`AGENT_INTERN_BACKENDS`** and the
server leaves the rest out, both their tools and their part of the routing guide. With
`antigravity,codex` that is 12 tools and about 6,400 tokens; with `codex` alone, 7 tools and about
3,400. These are estimates (characters of the instructions plus each tool's name, description and
schema, scaled to tokens), not exact tokenizer counts.

```bash
claude mcp add -s user agent-intern -e AGENT_INTERN_BACKENDS=antigravity,codex -- uvx agent-intern
```

The names are `antigravity`, `codex`, `copilot`, `cursor`, `claude`, `grok`, `opencode`, `kimi` and
`muse`, separated by commas or spaces. Unset, every backend is on, except that `claude` stays off
when the host is Claude Code (naming it here turns it on anyway). The plugin's server takes Claude Code's
own environment, so with the plugin, set the variable in the `env` block of
`~/.claude/settings.json` or in the shell you start Claude Code from. Restart Claude Code after a
change.

- A backend that's off has no tools at all, `*_status` included. Every other backend's `*_status`
  shows a `backends` row with what is on and off.
- An `agent_swarm` or `preset_swarm` worker on a backend that's off fails in place, as it would if
  that CLI weren't installed. The rest of the panel still runs.
- The three shared tools stay while any backend that can be a swarm worker is on (every one but
  Kimi).
- A name that matches no backend is ignored, and the `backends` row flags it. If no name matches,
  every backend stays on.

### Make Antigravity read-only by default

Antigravity has no OS sandbox, and by default `antigravity_ask`, `antigravity_continue` and an
`agent_swarm` agy task without a `sandbox` run unrestricted. Set **`AGENT_INTERN_AGY_DEFAULT=plan`**
to make those calls run in agy's [plan mode](tools.md#antigravity_ask-plan) instead: agy reads and
answers, and writes a plan rather than editing files or running commands.

```bash
claude mcp add -s user agent-intern -e AGENT_INTERN_AGY_DEFAULT=plan -- uvx agent-intern
```

- An explicit choice still wins: `plan=false` on a call, or `sandbox: "danger-full-access"` on a
  swarm task, runs that one unrestricted.
- Images are unaffected, since generating one means writing its file.
- Plan mode is enforced by agy itself, not by the OS, and needs agy 1.1.12 or newer.
- `plan` is the only value. Anything else makes those agy calls fail with an error naming the
  variable rather than guess, and `antigravity_status` shows it as a problem in its `default mode`
  row. Unset, nothing changes.

Set it the same way as `AGENT_INTERN_BACKENDS` above (with the plugin, in the `env` block of
`~/.claude/settings.json`), and restart the host after a change.

## Troubleshooting

Start with `uvx agent-intern doctor` in a terminal: it shows what is installed and signed in, spends
no quota, and needs no host.

- **The server shows as failed in `/mcp`, or no agent-intern tools appear.** Run
  `uvx agent-intern --version` in a terminal. If the command is not found, uv is not on `PATH`: install
  it (see the [README](../README.md#quick-start)), open a new terminal and restart the host, since a
  running host keeps the `PATH` it started with. The first run downloads the packages and can be slow;
  running that command once warms uv's cache before the host starts the server.
- **Every tool shows twice (`agent-intern_…` and `plugin_agent-intern_intern_…`).** You installed the
  plugin and also ran `claude mcp add`. Keep one: `claude mcp remove agent-intern` drops the manual
  one, and `claude plugin uninstall agent-intern@agent-intern` (or `/plugin`) removes the plugin.
- **A tool call fails with "No such file or directory" or `[WinError 2]`.** The backend's CLI isn't on
  the host's `PATH`. Run `<backend>_status` or `uvx agent-intern doctor`, then install the CLI or set its
  `*_BIN` variable ([the overrides](#requirements)). An installer that edits `PATH` doesn't reach a host
  that is already running: restart it.
- **The sub-agent answers as if it saw no repo, or a call fails with "workspace … does not exist".**
  Pass `workspace` as the absolute path of an existing project directory. A `workspace` that isn't a
  directory is an error: the bridge no longer creates it (an empty directory made from a typo is what
  made a sub-agent look at nothing). `~` is expanded; a relative path is resolved against the server's
  working directory, which is wherever the host started it, and without `workspace` that directory is
  used. `workspace` is where the sub-agent starts, not a boundary.
- **Antigravity: a headless `agy -p` run answers without calling any tool.** It denies MCP calls unless
  `permissions.allow` allows them; see [Antigravity](#antigravity-the-agy-cli).
- **Claude Code asks before every call.** That is Claude Code's default; see
  [Approving the tools](#approving-the-tools-in-claude-code).
- **A new release is out.** Restart the host. A pinned install (`uvx agent-intern==X.Y.Z`) changes only
  when you change the number.

Still stuck? [Open an issue](https://github.com/SinanTufekci/agent-intern/issues/new/choose) with the
`doctor --verbose` output and say which host and install method you use.

## Requirements

- Python 3.10+
- **For the Antigravity tools:** [`agy`](https://antigravity.google/) 1.0.0+ on `PATH` (state-file layout re-verified on **1.0.15**; behaviour re-verified on **1.6.4**) and an active Antigravity / AI Pro session
- **For the Codex tools:** [`codex`](https://developers.openai.com/codex/) on `PATH` and logged in (`codex login`) — verified on **codex-cli 0.162.1** (note its [Windows sandbox caveat](security.md#security))
- **For the Copilot tools:** [`copilot`](https://docs.github.com/en/copilot/how-tos/copilot-cli) on `PATH` and logged in (`copilot` → `/login`, or a `COPILOT_GITHUB_TOKEN`/`GH_TOKEN` env) — verified on **copilot 1.0.105**
- **For the Cursor tools:** [`cursor-agent`](https://cursor.com/cli) on `PATH` and logged in (`cursor-agent login`, or a `CURSOR_API_KEY` env) — verified on **cursor-agent 2026.11.05**
- **For the opencode tools:** [`opencode`](https://opencode.ai/) on `PATH` (`npm i -g @opencode/cli` for 2.x, `npm i -g opencode-ai` for 1.x) — **no login needed** for its free `opencode/*` models; `opencode auth login` (or a provider env var) for everything else — verified live through the bridge on **opencode 2.2.5** (free models, Windows); 1.x verified end-to-end on **1.18.29**, re-verified on **1.19.5**. Any other major version, or one the bridge can't read, is refused with a clear message instead of running unfenced
- **For the Claude Code tools (hosts other than Claude Code):** [`claude`](https://claude.com/claude-code) 2.1.259+ on `PATH` (override with `CLAUDE_BIN`), signed in with `claude auth login` or an `ANTHROPIC_API_KEY` env — verified on **claude 2.1.319** / Windows. `claude_status` shows the version and how you're signed in (method, plan, login expiry), never your e-mail or organisation
- **For the Grok tools (experimental):** [`grok`](https://docs.x.ai/build/overview) on `PATH` and logged in (`grok login`, or an `XAI_API_KEY` env) plus a SuperGrok / X Premium+ subscription — ask, continue, `read-only` and streaming community-verified on **grok 1.0.116 / Windows** ([#15](https://github.com/SinanTufekci/agent-intern/issues/15)); [Linux/macOS & `workspace-write` unverified](backends.md#experimental-backends)
- **For the Muse tools (experimental):** [`muse`](https://dev.meta.ai/docs/muse-code) installed and logged in (`muse login`, or a `META_API_KEY` env) with a Muse Code plan — the whole exec pipeline verified on **Muse Code 1.3.0** through its offline echo provider, [real model unverified](backends.md#experimental-backends)
- **For the Kimi tools (experimental):** [`kimi`](https://github.com/MoonshotAI/kimi-code) on `PATH` and logged in (`kimi login`, or an API key in `~/.kimi-code/config.toml`) — flag surface verified on **kimi 0.29.1**, [answer path unverified](backends.md#experimental-backends)

Each backend is independent — install only the CLI(s) you plan to use; the other tools simply report "not found" via their `*_status` tool.

> [!TIP]
> If `agy` isn't reliably on `PATH` (e.g. a new terminal or reboot drops it on Windows), set the
> **`AGY_BIN`** env var to its full path and the bridge will use that instead of `"agy"` — e.g.
> `AGY_BIN=%LOCALAPPDATA%\agy\bin\agy.exe`. Likewise, set **`CODEX_BIN`** if `codex` isn't reliably on
> `PATH` (the native Windows installer puts it under `%LOCALAPPDATA%\Programs\OpenAI\Codex\bin\`), and
> **`COPILOT_BIN`** if `copilot` isn't (the winget install lands under
> `%LOCALAPPDATA%\Microsoft\WinGet\Packages\GitHub.Copilot_*\copilot.exe`). Finally, set
> **`CURSOR_BIN`** if `cursor-agent` isn't reliably on `PATH` (the installer drops a `cursor-agent.CMD`
> shim a bare name can't launch on Windows), and **`OPENCODE_BIN`** if `opencode` isn't (npm drops an
> `opencode.CMD` shim with exactly the same problem). **`CLAUDE_BIN`** does the same for `claude`; **`GROK_BIN`**, **`KIMI_BIN`** and **`MUSE_BIN`** do
> the same for the experimental backends — though the Grok and Muse bridges already fall back to their
> installer's own directory (`~/.grok/bin`; `%LOCALAPPDATA%\Programs\muse` or `~/.local/bin`) on a
> `PATH` miss, which matters because those installers edit the user PATH and the change never reaches
> an already-running server.

The bridge uses only cross-platform Python (`Path.home()`, `subprocess`) and reads paths under
`~/.gemini/antigravity-cli/`, `~/.codex/`, `~/.copilot/`, `~/.cursor/`, `~/.grok/`, `~/.kimi-code/`,
and `~/.local/share/opencode/`, which the CLIs write the same way on every OS. **Developed and verified on Windows; macOS and Linux should work unmodified
provided the CLIs run there.** If you test it on those platforms, please open an issue / PR to confirm.
