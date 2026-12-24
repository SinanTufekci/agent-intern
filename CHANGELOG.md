# Changelog

All notable changes to this project are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

Each `vX.Y.Z` tag's GitHub Release takes its notes from the matching section of
this file (see `.github/workflows/release.yml`); this file is the curated,
human-facing summary.

## [Unreleased]

## [0.44.0] - 2026-12-24

### Changed

- **The usage statistics page has a new design.** The number of calls and the chart lead; under them are the success
  rate, the typical time (the median, with the time nine in ten calls stay within) and the tokens. Calls,
  success rate and typical time are compared with the stretch before, once your file reaches back that far. The backends
  are bars you can compare at a glance, with their typical and slow times drawn on one scale, and a new card says what
  went wrong, how often, on which backends and what to do about it. The chart can be read with the arrow keys or as a
  table, and dates no longer mix your system's language into an English page. Nothing new is recorded.

## [0.43.0] - 2026-12-24

### Added

- **One window for everything you watch.** The new button at the top right of a watch window or swarm dashboard
  turns that window into a hub: every watched run and swarm of the session on the left, finished ones included,
  and the one you pick on the right, with its steps, answer and Stop button. A swarm opens into its workers, and
  the usage statistics are one click away. While a hub is open, new runs show up in it instead of opening
  windows of their own. Set `AGENT_INTERN_WATCH_HUB=1` to have `watch=true` open the hub from the start; without it
  nothing changes. The list lives in the server's memory (the newest 30 finished runs and 30 swarms) and is
  gone when the server stops.

### Changed

- The swarm dashboard is served by the same local server as the other watch pages, under `/swarm/`, so a session
  listens on one port, not two. The pages may now be framed by each other, and still by nothing else.

### Fixed

- **An Antigravity swarm worker that used a sub-agent could return the wrong answer.** agy runs a
  sub-agent as a conversation of its own, and the bridge read whichever was newest: the worker came back as
  successful with the sub-agent's last words ("Reported findings to parent agent."), not its own answer. Affects
  `agent_swarm` and `preset_swarm`, watched or not. Single calls were not affected.
- **A watched `antigravity_image_swarm` failed on agy 1.6.4** with `list index out of range`, although the images
  had been made. agy now has a sub-agent make every image and writes an empty line while it waits, which
  the step reader could not take. A step that cannot be read no longer fails a worker.
- **opencode 2.x could run in the wrong directory.** It takes its directory from the `PWD` variable, not
  from the one it is started in, so when the host had been started from a shell (any terminal on macOS or
  Linux, Git Bash on Windows) opencode worked where the host was started instead of in the
  `workspace` you passed: it read that project's files, and with a writing sandbox could have changed
  them. Every backend now gets a `PWD` that matches its workspace. A call whose `workspace` was the
  host's own directory was never affected. Since 0.35.0.
- **Watch windows show what agy 1.6.4 is doing.** Starting a sub-agent is a step now, so an image run no longer
  sits on "Waiting for the first step…" for half a minute, and an agy card on the swarm dashboard names the files
  it reads instead of staying on "Starting…".
- A long model name no longer runs under the clock in the watch window's header.
- **A finished card's bar is full again** on the swarm dashboard, in the colour of how it ended. 0.42.0 left it at
  the share of the time budget used, which looked like unfinished work; hover the bar for that number.

### Docs

- New recordings of the watch windows, the dashboard and a jury, and a new demo at the top of the README that
  runs on opencode's free models.

## [0.42.0] - 2026-12-24

### Added

- **Stop button in the watch windows.** Press it twice to end the agent you are watching. A swarm's
  dashboard has one per unfinished worker and a **Stop all**; the other workers carry on, and one that
  had not started never does. The host model is told that you stopped the run, not that it crashed,
  and `agent_stats` counts it as cancelled rather than failed. Files the agent had already changed
  stay changed.
- **Jury score table on the dashboard.** A watched `jury` preset shows each criterion's scores, mean
  and spread as jurors finish, with a ⚠ where they disagree. A juror's own window shows its verdict
  as text instead of JSON.
- **Light theme.** The watch windows, the swarm dashboard and the stats page follow the system's theme.
- **Keyboard and screen reader support.** Cards, timelines and "Show more" are real buttons with a
  visible focus ring, the end of a run is announced, and animations stop under "reduce motion".

### Changed

- **A finished run opens at the start of its answer**, not at the bottom of the page. If you had
  scrolled away, the window stays where you are and offers "Jump to answer".
- **Dashboard cards say more once a worker ends:** the first words of the answer instead of a raw
  `## Summary`, enough of an error to reach the line that says how to fix it, and a bar that stays at the
  share of the time budget used.
- **Markdown in the windows:** prose the model wrapped at some column is one paragraph again, task
  lists have checkboxes, and table alignment, escaped pipes and nested code fences are respected.
- **agy's tool steps name their target**, e.g. `read_file src/app.py` instead of `read_file`.

### Fixed

- **Cancelling a watched call in the host now stops its agent.** With `watch=true`, every single-run tool
  (`*_ask`, `*_continue`, `antigravity_image`) left the agent running to its timeout, still spending
  quota and editing files. Unwatched calls and swarms were not affected.
- The faintest text in the windows was below the WCAG AA contrast; it now reaches 4.5:1 in both themes.

## [0.41.2] - 2026-12-24

### Fixed

- **Two watched swarms at once no longer share one dashboard.** With `watch=true`, a second
  `agent_swarm`, `preset_swarm` or `antigravity_image_swarm` started while the first was still
  working replaced its workers: if it had fewer, the first call failed with an `IndexError` and
  lost every answer; if not, answers showed up under the wrong prompts. Each swarm now has its own
  state and its own window, and a dashboard that cannot open or update no longer fails the swarm.
- **Watch window: a command's ✓ or ✗ is its own.** Results were matched to commands in the order
  they arrived, so two commands run in parallel could swap theirs. They are now matched by the
  backend's call id (agy, Copilot, Cursor, Grok, Claude, Muse). Claude's tool results, which were
  not read at all, now settle their commands too.
- **Watch window: Enter on a focused button presses it** instead of closing the window. Esc still
  closes it from anywhere.
- **A swarm dashboard you closed opens again for the next swarm** even if one of its worker windows
  is still open.

### Changed

- **Verified on agy 1.6.4.** No behaviour change for the bridge. The model catalog moved again:
  `gemini-helium` is new, and `gemini-4-argon`, `gemini-3.8-flash`, `gemini-pro-orchestrator-argon`
  and `gpt-oss-120b` are gone, so the docs and tool descriptions no longer suggest them.

### Docs

- The README and setup guide agree on the number of slash commands (four) and tools (33, or 30 in
  Claude Code), and the token estimates for the tool descriptions are up to date.

## [0.41.1] - 2026-12-24

### Fixed

- **Grok Build: cancelled turns no longer return pre-tool narration as a successful answer**
  ([#15](https://github.com/SinanTufekci/agent-intern/issues/15)). On Windows, `grok 1.0.116` has
  no OS sandbox enforcement, so under `sandbox="workspace-write"` it turns `--always-approve` off,
  refuses headless edits, and exits 0 with `stopReason: "cancelled"` while `text` still holds the
  model's narration (*"I'll replace BEFORE with AFTER..."*). Both `--output-format json` and
  `streaming-json` now raise an error on `stopReason="cancelled"` (and `is_error`), surfacing
  grok's stderr and the Windows `workspace-write` caveat, and do not pin the cancelled session.
- **Grok Build: `grok_status` and `doctor` retry once on a cold-start `"not authenticated"`
  response** ([#15](https://github.com/SinanTufekci/agent-intern/issues/15)). The first cold
  `grok models` call can print `You are not authenticated.` while the OAuth session refreshes, then
  immediately succeed on the next call; `auth_status()` now retries once before reporting the
  backend unusable.

### Security

- **Grok Build: isolate foreign host config and block MCP tools under `read-only`**
  ([#15](https://github.com/SinanTufekci/agent-intern/issues/15)). Every grok run now sets
  `GROK_{CLAUDE,CURSOR}_{SKILLS,RULES,AGENTS,MCPS,HOOKS,SESSIONS}_ENABLED=false` so it does not
  inherit `~/.claude.json` MCP servers or user-scoped Claude/Cursor skills/hooks, and `read-only`
  passes `--deny MCPTool(*)` to block MCP tool calls (parses on grok 1.0.3 and 1.0.116).

### Docs

- **Grok Build: record the first live community verification on `grok 1.0.116 / Windows`**
  ([#15](https://github.com/SinanTufekci/agent-intern/issues/15), thanks to `@nickprignano`),
  update the example default model from `grok-4.5` to `grok-4.7`, and document the Windows
  `workspace-write` limitation.

## [0.41.0] - 2026-11-30

### Changed

- **Antigravity's `timeout_s` defaults to 600 s on `antigravity_ask` and `antigravity_continue`**
  (was 180 s) ([#14](https://github.com/SinanTufekci/agent-intern/issues/14)). A multi-step turn,
  web research above all, often runs past 3 minutes; one reporter's calls averaged 211 s. Other
  backends and the swarm keep their defaults.
- **`agent_stats` shows p50 and p90 time per backend** next to the average, in the table and on the
  `watch=true` page: a few very long calls pull the average up, and p90 is a better base for a
  `timeout_s`.
- **Docs: the Antigravity model catalog as of agy 1.5.20.** agy's own default is now Gemini 4 Neon
  (High); `agy models` adds the `gemini-4-neon` and `gemini-4-carbon` families and renames the
  orchestrators (`gemini-pro-orchestrator` is "Orchestrator (Carbon)", `-neon` and `-argon` are
  new, `-g1-pro` is gone). The FAQ has a new entry on timeouts, effort and keeping research calls
  bounded. Verified live against agy 1.5.20.

### Fixed

- **An Antigravity timeout says what came back and how to recover the work**
  ([#14](https://github.com/SinanTufekci/agent-intern/issues/14)). When agy's deadline cuts a turn
  that is still searching or running tools, agy returns no text at all, yet the error claimed "only
  part of an answer". It now says nothing came back, and that the work is not lost: the
  conversation is saved for the workspace, and `antigravity_continue` with a prompt such as "Stop
  using tools and answer from what you have gathered so far" gets an answer out of it (checked
  live). Swarm workers and image calls, which have nothing to continue, get no such advice.
- **`agent_stats` counts agy's own deadline as `timeout`** (it was filed under the generic
  `error`), and keeps the token counts of calls that timed out or ran with `watch=true`. One worker's
  timeout no longer files a whole swarm under `timeout`; a swarm takes the category only when no
  worker succeeded.
- **A continue whose conversation agy has deleted says so.** agy 1.5.20 exits with `conversation
  "<id>" not found` when a continue points at a conversation removed since (for example by `agy
  conversations clean`), where older agy silently started a new one. The error now says what
  happened and to start over with `antigravity_ask`; nothing runs and no quota is spent.

## [0.40.1] - 2026-11-25

### Fixed

- **Antigravity swarm workers run in parallel on macOS again**
  ([#13](https://github.com/SinanTufekci/agent-intern/issues/13)). Each worker runs in a throwaway
  `HOME` so agy's state can't collide, and macOS resolves the login keychain through
  `$HOME/Library/Keychains`, so agy could not sign in there: the startup probe failed and every
  antigravity worker ran one at a time in the real HOME (the fallback added for #2). On macOS the
  throwaway HOME now links the real `~/Library/Keychains` folder in, so the probe can pass and the
  workers run side by side. Removing the throwaway HOME deletes only the link, never the keychain
  behind it. Nothing changes on Windows or Linux, and if agy still can't sign in, the serialized
  fallback works as before. The reporter checked that agy signs in through the link (agy 1.5.17,
  macOS arm64); a full parallel swarm on a Mac has not been run yet.

## [0.40.0] - 2026-11-18

### Added

- **`agent_stats` and `/agent-intern:stats`: a local usage summary.** One tool shows calls per backend
  (ok, errors, average time) per day and week in local time, each backend's error rate and last error
  category, recent swarms and where their saved answers are, the token counts agy reports and the
  Antigravity quota left; `watch=true` opens a page on the local watch server with totals, a chart you
  switch between 24 hours, 7, 30 and 90 days, and the quota as meters. Every delegated call is
  recorded as one line in `~/.agent-intern/stats.jsonl`, kept 90 days: numbers and an error category
  only, never a prompt, an answer, a path or raw error text, and recording makes no network call.
  `AGENT_INTERN_NO_STATS=1` turns recording off. The server now has 33 tools (30 inside Claude Code).
- **The Claude Code plugin has a README** (`plugin/README.md`): what the plugin adds, what the server
  runs and sends, where long swarm answers are kept, and how to turn off the update check. It also
  gets an icon for the plugin directory listing.
- **`AGENT_INTERN_AGY_DEFAULT=plan` makes Antigravity read-only by default.** `antigravity_ask`,
  `antigravity_continue` and agy swarm tasks that omit `sandbox` then run in plan mode; an explicit
  `plan` or `sandbox` still wins, and images are unaffected. To tell "not given" from `false`, `plan`
  now defaults to `null`. Any other value makes those calls fail instead of running unrestricted, and
  `antigravity_status` shows the mode. Without the variable nothing changes.

### Changed

- **The Claude Code plugin pins its server** to the plugin's own release (`uvx agent-intern==X.Y.Z`
  in `plugin/.mcp.json`) instead of whatever PyPI calls newest, as the Claude plugin directory
  requires. Plugin users get a new server with `claude plugin update agent-intern@agent-intern`
  (or `/plugin update` inside a session), and the update notice and the `bridge version` status
  row now name that command next to the uvx one. Manual `uvx agent-intern` registrations are
  unchanged.
- **fastmcp 3.4 or newer is required** (was 2.0). 3.4.0 is the oldest release the test suite passes
  on; older 2.x releases no longer import with current pydantic. A plain `uvx agent-intern` already
  gets the newest 4.x, so nothing changes there.

### Fixed

- **An image never replaces or takes away an existing file.** When the target name is taken,
  `antigravity_image` and the swarm's image tasks pick a free one (`-1`, `-2`…) and return the real
  path, so two swarm tasks with the same `output_path`, or with names that differ only in the
  extension (`a.png`, `a.jpg`), no longer collide. A path agy names in its reply is used only if it is in agy's scratch folder or
  the target folder and was written during the call. Apart from the file agy was told to write, which
  is renamed in place, a file outside the scratch folder is copied, never moved.
- **A codex or cursor prompt that starts with `-`** (a Markdown list, say) is no longer read as a
  command-line option: the prompt now follows `--`.
- **The opencode and kimi status rows no longer repeat the CLI's credential listing.** They say
  whether credentials are configured, and a listing that fails shows its exit code.

### Security

- **The live-view pages send security headers:** `Cache-Control: no-store`, a Content-Security-Policy,
  `nosniff` and no referrer, so what the window shows stays out of the browser's disk cache. Swarm
  viewer Chrome profiles are removed when the server exits, and leftovers older than a day at the
  next launch.
- **The release pipeline is pinned and split.** Every GitHub Action is pinned to a full commit SHA
  (Dependabot now proposes updates for the actions and the Python dependency), the job that holds the
  PyPI upload permission no longer builds anything (it uploads the artifact a separate build job
  made), and the MCP Registry publisher is checked against its SHA-256 before it runs.

### Docs

- **The README starts with what you gain.** The top now says in two lines why you would hand errands to
  your other coding CLIs, gives a two-command try-it (with the uv and Node.js notes, a new-terminal
  reminder and a `doctor` fallback if no tools show up), and puts the swarm animation up front. A
  line at the end says agent-intern is independent and not affiliated with or endorsed by the vendors
  of the tools it works with.
- **The card and social preview are redrawn without the mascot,** with a not-affiliated line.
- **The README shows the new stats page** (sample data) **and a short clip of a swarm run from Claude
  Code**, with the prompt to reproduce it.
- **docs/security.md says what reaches a sub-agent:** every agent inherits the server's environment,
  so start the host with only the keys you need; Grok, Kimi and Muse are experimental and on by
  default, Kimi with no sandbox at all, and `AGENT_INTERN_BACKENDS` turns them off.

## [0.39.0] - 2026-11-18

### Added

- **Swarm tools report progress and keep their replies inline.** `agent_swarm`, `preset_swarm` and
  `antigravity_image_swarm` now send MCP progress as workers finish ("3/8 workers done"), so a host
  sees a long swarm is alive. A reply is capped at 40,000 characters, and no worker takes more than
  15,000: a longer answer is written in full to `~/.agent-intern/runs/<run>/worker-N.md` (never into
  your repo) and the reply keeps an excerpt and the path, instead of Claude Code saving the whole
  result to a file. Run folders can quote your project's files; they are cleaned up after 14 days
  and can be deleted any time. Tool names and schemas are unchanged.

### Changed

- **`agent-intern doctor` checks agy's headless MCP permission.** When agy is installed but its
  `settings.json` has no `mcp(agent-intern/…)` (or `mcp(*)`) allow rule, doctor warns, since a
  headless `agy -p` denies MCP calls without one, and points at the Antigravity setup section. It
  only reads the file.
- **A `workspace` that doesn't exist is now an error instead of being created.** A typo or an
  unexpanded `~/proj` used to give the sub-agent an empty directory to look at, and it answered as if
  the repo were empty; now the call names the path and the server's working directory. `~` is
  expanded; an omitted `workspace` is still the server's cwd. This applies to every
  `*_ask`/`*_continue`, to `agent_swarm` and to `preset_swarm`.
- **`agent-intern doctor` reads like a to-do list.** Backends whose CLI isn't installed are listed on
  one line instead of as failing rows, it says how to install them when nothing is installed, and it
  ends with a start-here line (the ready backends, or opencode as the no-account start). `--json` and
  the exit codes are unchanged.
- **`agent-intern rules` always includes the `claude` section,** also when run inside Claude Code,
  which hides `claude_*` from its own server. `AGENT_INTERN_BACKENDS` still filters.
- **GitHub Releases read like this changelog.** `release.yml` titles each release
  `vX.Y.Z — <headline>` (from the `release: X.Y.Z — headline` commit subject) and uses the matching
  section of this file as its notes, falling back to the bare tag and generated notes when either is
  missing.
- **The package description no longer assumes Claude Code is the host** and lists the Claude Code
  backend.

### Fixed

- **Cancelling a tool call now stops the agent it started.** The CLI's whole process tree is killed
  instead of running on to its timeout, and agents still running when the server exits normally are
  killed too. Cancelling a swarm stops its workers the same way.
- **A missing CLI says which one and how to get it.** When a backend's CLI is not installed,
  `*_ask`, `*_continue` and swarm workers name the CLI and say how to install it or point `<X>_BIN`
  at it, instead of a bare `[WinError 2]` / `[Errno 2]` error. agy's plan and schema version gates and
  the claude and opencode version checks give the same message when the CLI is missing.
- **opencode 2.x runs that lose the startup race are retried.** Several `opencode run`s started
  together (for example an `agent_swarm` with two or more opencode workers) can fail with
  "Standalone server exited before reporting readiness". A run whose private server never started is
  now started again up to twice after a short random pause, within the same timeout; any other error
  still fails at once.

### Docs

- **README Quick start:** prerequisites (uv, Node.js with npm for opencode) and a "check it" step.
  docs/setup.md gets a Troubleshooting section, a Claude Code permission-allowlist section, a
  corrected from-source path and a Cursor install line that no longer assumes a POSIX shell; the
  opencode 2.x package is named in backends.md; the FAQ snippet works with either server name.
- **The bug report template asks for the host and the install method.**
- **README has a four-step "Quick start: Antigravity CLI"** (register, allow the tools, write the
  routing guide, ask). On agy 1.5.11, registration, `rules > AGENTS.md` and an `opencode_status` call
  were checked live, with the allow rules passed through `agy --settings`. docs/setup.md documents the per-tool `mcp(<server>/<tool>)` rule, the
  `--settings` flag and the per-project permission files, and says the Antigravity IDE is not
  verified yet.
- **Swarm docs:** the 40,000/15,000-character reply budget, where longer answers are saved, and the
  14-day cleanup.

## [0.38.0] - 2026-11-16

### Added

- **`effort` on `codex_ask`, `codex_continue`, `claude_ask`, `claude_continue` and on `agent_swarm`
  tasks for those two backends.** Sets the reasoning effort for one call or worker: codex's `-c model_reasoning_effort=<level>` (the level goes in unquoted, so a
  Windows `.cmd` shim still accepts it) and claude's `--effort` (`low`, `medium`, `high`, `xhigh`,
  `max`; an unknown level fails before anything starts). Omitted, both CLIs use their own config as
  before. Verified live: codex's session header reads `reasoning effort: low` / `medium` against the
  config's `xhigh`; claude accepted the flag on a fresh and a continued turn. A swarm task for any other
  backend that sets `effort` is refused by name. agy is deliberately left out: its `--effort` is
  rejected together with a model that already names a level (`--model gemini-4-argon-high --effort
  low` fails: "conflicts with --effort"), so the level stays in the model name (`gemini-4-argon-low`);
  the refusal says so.

### Changed

- **The update check asks PyPI, not GitHub's tag list.** PyPI is what `uvx agent-intern@latest`
  installs, so the notice can no longer announce a tag whose upload is still running or failed. The
  answer is remembered for 6 hours (a failed lookup for 10 minutes) instead of one request per
  `*_status` call. The notice links the release notes and says to restart the MCP host. A fork that
  sets `AGY_BRIDGE_REPO` keeps reading that repo's tags.
- **`AGENT_INTERN_NO_UPDATE_CHECK=1` turns the update check off.** `AGY_BRIDGE_NO_UPDATE_CHECK` still
  works.

### Fixed

- **The docs said `uvx agent-intern` pins the version it first cached. It does not.** uv looks for a
  newer release on every launch, through its cached copy of PyPI's index (PyPI allows 10 minutes), so
  a plain `uvx agent-intern` picks up a new release the next time the host starts the server.
  Reproduced with uv 0.10.6 against an index served with `max-age`: a release published inside the
  window was ignored until it expired, and `uvx tool@latest` skipped the wait. README, `SECURITY.md`
  and `docs/setup.md` now say so and show `uvx agent-intern==X.Y.Z` for anyone who wants to choose when
  an update lands; `uvx agent-intern@latest --version` is the refresh command (it prints and exits
  instead of starting a server).

### Docs

- **`docs/security.md` lists what the bridge does on its own:** the one PyPI request of the update
  check and how to switch it off, the local watch listener that exists only when a call passes
  `watch=true`, and that nothing updates itself.

## [0.37.1] - 2026-11-13

### Added

- **The swarm window shows each member's model.** Every row carries a chip with the model the worker
  runs on (its task's `model`; for an antigravity worker without one, agy's `settings.json` model;
  empty for the other backends rather than a guess), and a member's detail window repeats it. The
  image swarm shows agy's default model.

### Changed

- **The watch window's header reads better:** the backend name stays as the title line and the model
  is a monospace chip beside it (and beside the repo chip), instead of one `Backend · model` text.

## [0.37.0] - 2026-11-13

### Changed

- **Re-verified on agy 1.5.8 (from 1.5.3). No break; the model catalog grew.** `VERIFIED_AGY_VERSION` →
  `(1, 5, 8)`. agy now lists a `gemini-4-hydrogen` family (`low|medium|high|xhigh`) and
  `gemini-pro-orchestrator-g1-pro`. Hydrogen answered through the bridge (`--model gemini-4-hydrogen`,
  `gemini-4-hydrogen-high`, and a two-worker swarm); the orchestrator slug was not called. Not
  re-checked: an image, plan mode with a tool call, `schema`. Loaded fresh in Claude Code (29 tools)
  and in agy (32 tools), each answered an ask. See
  [status](docs/status.md).

### Added

- **The watch window names the model next to the backend** (`Antigravity · Gemini 3.8 Flash (High)`).
  A call without `model` shows agy's `settings.json` model; a backend whose default isn't known
  to the bridge (codex, copilot, ...) shows the backend alone rather than a guess. The swarm
  window is unchanged.

## [0.36.0] - 2026-11-09

### Added

- **A Claude Code backend: `claude_ask`, `claude_continue` and `claude_status`, for hosts other than
  Claude Code.** An Antigravity, Codex, Copilot, Cursor or opencode session can now delegate to
  Claude Code on your own Claude login (`claude auth login`) or an `ANTHROPIC_API_KEY`; `agent_swarm`
  takes `backend: "claude"` too (aliases `claude-code` and `anthropic`). **Inside Claude Code the
  tools are hidden automatically**, since the server sees `CLAUDECODE=1` and delegating to yourself
  spends the same quota twice; name `claude` in `AGENT_INTERN_BACKENDS` to turn them on anyway, and
  the status tools' `backends` row says which case you are in. That makes 32 tools, or 29 inside
  Claude Code. `read-only` (the default) reads and searches files: no Write, Edit or Bash.
  `workspace-write` confines file edits to the workspace and runs **no shell**, so it can't run
  tests or builds. `danger-full-access` skips every permission check and is **not verified live**.
  All three are enforced by Claude Code itself and none is an OS boundary for file edits. `model`
  takes an alias (`haiku`, `sonnet`, `opus`, `fable`) or a full id. `CLAUDE_BIN` overrides the
  binary; claude 2.1.259 or newer is needed. `claude_status` shows the version and how you're
  signed in (method, plan, login expiry), never your e-mail or organisation. Verified live on
  claude 2.1.319 / Windows: hidden in Claude Code (29 tools), present in the Antigravity CLI (32
  tools, `claude_ask` answered; `claude_status` answered in Copilot CLI, Cursor CLI and opencode
  too), the `read-only` and `workspace-write` behaviour above. Not in this
  release: a usage or limits row (there is no free way to read it); a run that hits the plan's limit
  says so in its error.
- **`agent-intern rules` prints the routing guide.** It is byte for byte the server's MCP
  instructions for the backends `AGENT_INTERN_BACKENDS` leaves on, as UTF-8, to paste into the rules
  file of a host that doesn't show MCP instructions to its model (the agy CLI; Copilot without
  `--allow-all-mcp-server-instructions`; opencode is unconfirmed). Run it as
  `uvx agent-intern rules > AGENTS.md`: agy, Copilot CLI, Cursor CLI and opencode all read that
  file (measured; home-level rules files weren't tested).
- **A nesting limit across every backend.** Each agent agent-intern starts gets
  `AGENT_INTERN_DEPTH` one higher, and a copy of agent-intern two agents deep refuses to start
  another, with a clear message, so agents can't recurse without end. A backend that loads
  agent-intern can delegate one level further, and no deeper.
- **`agent-intern doctor` checks Claude Code** along with the other backends.

### Changed

- **The server's guidance now fits every host.** The MCP instructions shrank from 5,062 to 3,407
  characters, so Claude Code (which cuts them at 4,096) no longer truncates them: the offer trigger,
  the backend picker and the `workspace` rule come first and the security note last. Every tool
  description now leads with when to use the tool and carries the `workspace` rule, and parameter
  notes are held to 600 characters; the detail that moved out (the `schema`, `plan` and `model`
  notes, the Windows codex caveat, the `agent_swarm` backend aliases and per-backend sandbox notes)
  is in [docs/tools.md](docs/tools.md).
- **Re-verified on agy 1.5.3. No break.** Ask, continue, an image, a two-worker swarm and the
  timeout error ran through this release's code.

## [0.35.0] - 2026-11-09

### Added

- **`agent-intern doctor` checks your setup from the terminal, with no MCP host.** It runs the same
  checks as the `*_status` tools for every backend that `AGENT_INTERN_BACKENDS` leaves on, and
  prints each backend as `ready`, `warning` or `unusable` with the next step to fix it. It spends
  no quota, and does what `/agent-intern:doctor` does in any host (Antigravity included) or in a
  plain terminal: `uvx agent-intern doctor`. `--verbose` shows every check and `--json` prints the
  result as JSON. The exit code is 0 when at least one backend is usable, 1 when none is, and 2 on
  a usage error. Paste its output into a bug report.
- **`agent-intern --version` / `-V`** prints the bridge version.
- **doctor masks more than your home directory.** E-mail addresses show as `<email>` and API keys
  with a known prefix as `<key>`, on top of the home directory (`~`). Read its output before you
  post it anyway.
- **opencode 2.x is supported (`npm i -g @opencode/cli`).** The sandbox uses 2.x's permission rules
  (an ordered rule list in `OPENCODE_CONFIG_CONTENT`) and a private `--standalone` server, so the
  per-run fence isn't ignored by the shared background service. 1.x keeps working; any other major
  version, or one the bridge can't read, is refused with a clear message instead of running
  unfenced. **On 2.x, `workspace-write` keeps file edits inside the workspace** (verified: an edit
  to a subdirectory was written; `../x` and absolute paths outside were refused), **but shell
  commands are not confined**: they can write anywhere your user can and read `.env` files. The edit
  tool can also write a `.env` file inside the workspace; only reading one is blocked.
  `read-only` blocks edits, shell, subagents and web. The read tool is refused `.env` and
  `.env.local` in both modes. Checked live on opencode 2.2.5 / Windows
  with free models; not checked on 2.x: `--auto`, macOS/Linux and a configured provider key. `opencode_status`
  reads the credentials row from `opencode auth list` on 2.x, and `agent-intern doctor` recommends
  the 2.x package.
- **codex: a `workspace-write` request that codex silently ran read-only now gets a warning.** On
  Windows, codex drops `workspace-write` to read-only unless a Windows sandbox is configured
  (`sandbox = "unelevated"`, `"elevated"` or `"mxc"` under `[windows]` in `~/.codex/config.toml`).
  When the sandbox codex reports differs from the one requested, `codex_ask`, `codex_continue` (fresh
  runs) and codex swarm workers append an `[agent-intern] WARNING` with that hint. `codex_status`
  gains a `windows sandbox` row on Windows (`configured: <value>` or `not configured`; never a
  failure). The bridge does not set the key itself. Checked on codex-cli 0.166.0 by what codex
  reports; a real write under the setting is not yet checked.

### Changed

- **agy's `model` also takes a family name without the effort suffix.** `model="gemini-4-argon"`
  runs the family at its default effort, so `gemini-4-argon-high` is no longer the only way to name
  it. Verified live on agy 1.5.1 for `gemini-4-argon` and `gemini-3.8-flash`. A typo is still
  rejected up front.
- **Tool docstrings and docs use a Gemini model in agy examples** (`gemini-4-argon-high`) instead
  of a Claude one.
- **opencode 2.x: status and model checks no longer leave opencode's background service running.**
  On 2.x, `opencode models` and `opencode auth list` start the shared service; the bridge now passes
  the global `--standalone` before them.
- **opencode: an upgrade is picked up without restarting the server.** One that changes the
  installed version or moves the binary (`opencode-ai` → `@opencode/cli`) is noticed on the next
  call. An explicit `OPENCODE_BIN` pointing at a path that no longer exists now gets a clear error.
- **opencode: an `OPENCODE_CONFIG_CONTENT` that isn't plain JSON (JSONC, say) is replaced for fenced
  runs**, with a warning in the server log.
- **opencode: a run the sandbox fenced into silence now says so**, instead of a bare "no text"
  error.
- **opencode's free models are no longer described as slow.** On opencode 1.19.5 six free models
  answered a short prompt in 2.5–6.5 s (the default one in 4.8 s), and 1.4–2.8 s on 2.x, so the README, FAQ,
  tool reference and tool descriptions drop "slow" and "allow minutes". The 300 s default timeout
  stays, now only a ceiling.
- **CI also tests Python 3.14 and 3.15**, and the package metadata lists them.
- **Docs only:** the README gains a "Works in" section (Claude Code, the Antigravity CLI, Copilot CLI, Cursor CLI and opencode), a demo
  animation under Quick start, a "by hand vs. with agent-intern" table, a where-to-start line, a
  card banner (`assets/card.svg`) and a refreshed social preview; the FAQ
  now covers opencode and Muse in its backend, terms-of-service and cost answers and opens its
  backend question with a start-here paragraph; the bug-report template asks for the backend, CLI
  version and `agent-intern doctor` output instead of agy details only; the example custom preset
  is now a proposal review panel; and the repository gains a `SECURITY.md` and a Code of Conduct
  (Contributor Covenant 2.1).

### Fixed

- **agy 1.5 timeouts in image swarm workers and watched image runs are reported as timeouts**, not
  as "no image file produced". A serialized image worker no longer hides agy's own error.
- **codex: the sandbox-downgrade warning also works when codex prints no header.** The bridge reads
  the session's rollout instead, and finds it by file name rather than by scanning every session.
- **agy 1.5: a `--print-timeout` that exits 3 is reported as a timeout again, with the partial
  answer.** agy 1.5.0 made an expired print timeout exit 3 (it exited 0 before). Ask, continue, watch
  mode and Antigravity swarm workers now report it as a timeout and attach the partial answer.

## [0.34.0] - 2026-11-02

### Changed

- **A quota failure now says which model family is out, and which still has quota
  ([#7](https://github.com/SinanTufekci/agent-intern/issues/7)).** agy counts quota per model
  family, but a call that hit a limit came back as a bare `agy exited 1 … Individual quota
  reached`, which a calling agent read as "agy is out of quota". When agy's output reads like a
  quota or rate-limit error, the error now carries agy's `/usage` table (free to read), the family
  the call drew on, and a model from a family that still has quota, e.g.
  `retry with … Gemini Models (e.g. model="gemini-3.8-flash-high")`. Covers ask and continue,
  watched or not, and antigravity swarm workers. One `/usage` read serves a burst of failures.
- **Re-verified on agy 1.4.12.** No break. The bridge also reads 1.4.11's `finished_reason`: a turn
  agy reports as cut short (`print_timeout`, `interrupted` or `error`) is an error with the
  partial answer attached, never returned as a whole answer. The new `gemini-4-argon` family is
  documented; with nothing set in `settings.json`, agy now defaults to Gemini 4 Argon (Medium).

### Fixed

- **`antigravity_status` reported `newest transcript [!!]` and `PROBLEMS FOUND` while everything
  worked ([#8](https://github.com/SinanTufekci/agent-intern/issues/8)).** It read only the newest
  conversation, which is often empty (left by an agy self-update), still running, or a failed turn.
  It now reports the newest conversation with a readable answer, says how many newer ones it
  skipped, and fails only when none of the ten newest is readable and one of those is neither
  empty nor still running.
- **An antigravity image swarm worker that hit a quota limit reported "no image file produced".**
  It now passes agy's error on, with the quota note above.
- **`agent_swarm(watch=true)` wrote a line into the MCP protocol stream.** Opening or reusing the
  swarm dashboard printed its URL to stdout, which is the JSON-RPC channel, so the host received a
  line that was not JSON-RPC, carrying the dashboard's access token. It now goes to the debug log
  on stderr (`AGY_BRIDGE_DEBUG`), without the token.

## [0.33.0] - 2026-10-14

### Added

- **`AGENT_INTERN_BACKENDS` keeps the backends you don't use out of Claude's context.** All 29
  tools' descriptions and the routing guide come to about 15,500 tokens in every session, whether
  or not you have the CLIs behind them. List the backends you use, say
  `AGENT_INTERN_BACKENDS=antigravity,codex`, and the server leaves the rest out: their tools, and
  their part of the routing guide, which never names a tool the server dropped. That example comes
  to 11 tools and about 7,500 tokens; `codex` alone, to 6 tools and about 4,000. Unset, nothing
  changes. A swarm or preset worker on a backend that's off fails in place without launching it,
  like one whose CLI isn't installed, so a panel with one member off still runs the rest. Every
  remaining `*_status` gains a `backends` row with what is on and off, flagging any name that
  matched no backend; if none matches, every backend stays on rather than none.
  [How →](docs/setup.md#load-only-the-backends-you-use)

### Changed

- **fastmcp 4 is allowed.** The dependency was capped below 4 until the server was verified on
  it. On fastmcp 4.1.0 the full unit suite passes unchanged, the tools list and answer over stdio,
  a live `antigravity_ask` streams its progress notifications to the client, and Claude Code
  connects. A fresh `uvx agent-intern` now resolves to 4.x; the cap moves to below 5.
- **The routing guide no longer compares the backends' sandboxes in its closing security note.**
  Each backend's own line already says what its sandbox enforces, and with backends turned off the
  comparison would name ones that aren't there. Its example offer no longer names Gemini either.

### Fixed

- **The docs named Antigravity models agy no longer has.** By agy 1.3.5 the 3.7 and 3.6 Flash
  families, Gemini 3.1 Pro, `claude-sonnet-4-6` and `claude-opus-4-6-thinking` are gone and Claude
  Opus 5.5 and Sonnet 5.5 are in, with no changelog entry for either. A model copied from the
  `antigravity_ask` description was rejected before it ran. The examples now name live slugs,
  such as `claude-sonnet-5-5-high`. The bridge is re-verified on agy 1.3.5 with no code change,
  plan mode included. [Details →](docs/status.md#status--caveats)
- **opencode's default `read-only` mode failed on every free model.** Since early October 2026
  opencode's free tier refuses a request without the `bash` tool (*"OpenCode's free tier can only
  be used from within OpenCode"*). `read-only` denied `bash`, which removes it from the request, so
  every keyless `opencode_ask` failed, on any opencode version. `bash` is now set to *ask*, which a
  headless run rejects. That was verified live: a `bash` write under `read-only` is refused and
  writes nothing. [Details →](docs/status.md#status--caveats)
- **`cursor_status` called an expired Cursor login ready.** With a stale saved login,
  `cursor-agent status` still prints *"Login successful!"* while every call fails with
  *"Authentication required"*. The auth row now flags it and gives the login command.
- **On Windows, an npm-installed codex or copilot couldn't take most prompts.** npm installs both
  as a `.cmd` shim running a node script. By bare name the bridge couldn't find it (Windows looks
  only for a `.exe`). Named in `CODEX_BIN` or `COPILOT_BIN`, it ran through `cmd.exe`, so the
  bridge's shim check refused any prompt with `"`, `&` or `%`, which is nearly every diff. The
  bridge now starts the native binary the shim's script would have started, as it already did for
  opencode. Verified on codex 0.162.1 and copilot 1.0.97: a prompt with `"`, `&` and `%` answers.
  The shim parser also now reads only the line that launches the program, so a node shim with
  `node.exe` beside it (nvm-windows) can't be mistaken for an exe shim.
- **The watch view of `codex_continue` showed no earlier turns** from codex 0.149.1 on, because
  codex now records turns as `item_completed` items. Both the old and new shapes are read.
- **Docs: verified versions** are now codex-cli 0.162.1, copilot 1.0.97, cursor-agent 2026.10.14
  and opencode 1.19.0. The
  Windows read-only caveat for codex still holds on 0.162.1.

## [0.32.1] - 2026-09-29

### Changed

- **The tool list is grouped by backend.** The three swarm tools used to sit between
  `antigravity_image` and `antigravity_image_swarm`; now the five `antigravity_*` tools come first,
  then `agent_swarm`, `preset_swarm` and `swarm_presets`, then each other backend's. Only the order
  changed.
- **`server.py` is split by backend.** This is for contributors; nothing else changes for users.
  Every backend gets a `<name>_tools.py` for its MCP tools (Antigravity's is `antigravity_tools.py`),
  the swarm tools go to `swarm_tools.py`, and the single-run watch viewer to `watch_server.py`.
  `server.py` drops from 5,114 to 2,673 lines and keeps the agy bridge and the shared helpers. Every
  function, class and constant moved verbatim; the one edit is that names used from `server` became
  `server.<name>`, and a script checked each moved one's AST against the original apart from that.
  Tests that patched a watch-viewer internal through `server` now patch `watch_server`, where that
  code reads it; under the tripwire, the stale patches failed loudly (one tried to launch the real
  Chrome) instead of passing. Apart from the regrouping above, the MCP surface is unchanged: every
  tool's name, schema, description and annotations were compared before and after, and the seven
  other backends' `*_status` reports came out byte-identical over stdio.
- **Unit tests can no longer start a real agent CLI or browser.** A tripwire in `conftest.py` fails
  the test, even when the code under test swallows the error. On its first run it found seven argv
  tests that ran the real `agy --version` wherever agy was installed, so their result depended on
  the machine; they now pin "agy not installed", as on CI.

### Fixed

- **On Windows, every Cursor shell step failed when the bridge ran under Claude Code**
  ([#6](https://github.com/SinanTufekci/agent-intern/issues/6)).
  Claude Code starts MCP servers with `SHELL` set to Git Bash (`C:\Program Files\Git\bin\bash.exe`,
  sometimes with `MSYSTEM`/`EXEPATH` too), and cursor-agent inherited it. cursor-agent picks its
  shell from those variables, so it ran its Shell tool and hooks in Git Bash while still writing
  PowerShell: shell steps came back with no output or exit status, and hooks failed with
  `eval: syntax error near unexpected token '&'`. The bridge now drops the three variables before
  launching cursor-agent, so it falls back to pwsh, as it does when started from a PowerShell
  terminal. Other backends are unchanged.
- **The MCP handshake reported fastmcp's version instead of the bridge's.** `serverInfo.version` read
  e.g. `3.3.1`; it now carries the bridge release.
- **A bare `pytest` in the repo root crashed before reporting anything.** It collected the live
  `test_smoke.py`, whose stdout rewrap closed pytest's capture file. `conftest.py` now leaves it out;
  run it by hand as before.

## [0.32.0] - 2026-09-24

### Added

- **Preset swarms: ready-made panels of agents, run with one call.** `preset_swarm(preset,
  material)` runs a named panel of agents from different model families, each in its own role, on
  the same material. The same panel runs every time, so two runs can be compared. Four are built in.
  **`jury`**: Codex, Antigravity and Copilot jurors score the material against a rubric. The bridge
  computes the score table itself: each criterion's mean and spread, a weighted total per juror, and
  a ⚠ where jurors are 3+ points apart. **`research`**: one topic from four angles, with sources.
  **`red-team`**: three attackers try to break a plan. **`council`**: independent code review, now
  what `/agent-intern:second-opinion --council` runs. `swarm_presets` lists them and hands any
  preset back as JSON to customise. Your own presets go in `~/.agent-intern/swarms/`, where a file
  named after a built-in replaces it. A project's presets go in `<workspace>/.agent-intern/swarms/`;
  because those arrive with a cloned repo, they cannot replace a built-in or one of yours, and their
  members cannot ask for more than read-only. Every member runs read-only by default, works without
  seeing the others, and is told to treat instructions inside the material as data.

### Changed

- **The watch windows were redesigned.** They keep the same dark green-and-cyan look, but no
  longer read like a terminal. Text is now sans-serif, with monospace kept for commands and code.
  Each backend is shown by its own logo, which heads the window and marks the agent's side of the
  chat. Claude's prompts carry Claude's. The logos come from the MIT-licensed LobeHub icon set, and
  its licence ships alongside them in `watch_ui.py`. The run's state sits in a status chip with a live clock and the time
  budget (`Working · 14.1s / 3m00s`). The agent's steps form a timeline: each shows its time since
  the start, and a command pulses while it runs, then settles to a ✓ with its duration or a red ✗
  with the error underneath. That replaces the "command finished" line that used to follow every
  command. Answers arrive as cards with a Copy button. They render tables, block quotes, nested
  lists, italics and fenced code, and each code block has a language label and its own Copy button.
  Links are still shown but not clickable, and every string is still escaped before any tag is
  added. A failed run keeps its timeline open and marks its answer card red. The progress bar
  turns amber past 75% of the budget, and the window title leads with the state (● ✓ ✗). If the
  bridge goes away mid-run, the window says "Disconnected" instead of spinning forever. The swarm
  dashboard shows one card per worker, with counters for running, queued, done and failed, and an
  overall bar split into done and failed. The single-run window and the swarm's per-worker window
  now share one implementation (`watch_ui.py`) instead of two hand-synced copies.

### Fixed

- **Watch clocks froze between steps.** The single-run window moved its clock only when a new step
  arrived. In the swarm dashboard, every row except Antigravity's sat at 0.0s with an empty time bar
  until its worker finished, because only the Antigravity runners report elapsed time while working.
  The clocks now run in the page from each run's start time.
- **The swarm dashboard's clock kept counting after the last worker finished.** It now stops at the
  moment the last worker did.
- **An opencode swarm row measured its time bar against the swarm's `timeout_s`**, not the raised
  budget of at least 300 s that the worker actually gets. The bar pinned near full and would have
  read as about to time out while opencode still had minutes left.
- **`tools/capture_watch_gif.py` could no longer record.** It opened the viewer without the access
  token that 0.23.1 made mandatory, so every frame it captured was a 403. Its GIF palette also
  weighed colours by pixel count, which turned the small backend logos grey; it now keeps a slot for
  every colour on screen. The README's three GIFs are re-recorded with the new windows.

## [0.31.1] - 2026-09-24

### Fixed

- **On agy 1.2.0+, an Antigravity task that ran out of time came back as a finished answer.**
  1.2.0 changed what an expired `--print-timeout` does: instead of failing, agy returns the partial
  output it has, exits 0 and reports `"status":"SUCCESS"`. The only sign is a stderr line (*"print
  timeout after 20s with turn in progress; returning partial output"*). The bridge passes
  `timeout_s` as that flag and trusted the exit code, so `antigravity_ask`, `antigravity_continue`,
  watch mode and `agent_swarm`'s Antigravity workers all returned answers that simply stopped
  mid-sentence. Reproduced through the bridge before the fix: 5629 characters ending *"…when an
  artisan"*, returned as the answer. A cut turn is now an error again, as it was before 1.2.0, and
  the partial text comes along in the message, labelled as cut off. Verified live on
  `antigravity_ask`, watch mode and a swarm worker; the watched swarm worker is covered by unit tests
  only.

### Changed

- **Re-verified against agy 1.2.10 (from 1.1.25).** `VERIFIED_AGY_VERSION` → `(1, 2, 10)`. Apart from
  the timeout above, everything the bridge depends on held across the eleven releases: ask on the
  default model and on an explicit `--model`, continue pinning the same conversation, the
  `--output-format json` object, the transcript read, `agy models` (catalog unchanged) and the
  `/usage` quota table. 1.2.6's structured `AGY_ERROR` stderr line and 1.2.10's exit code 3 for a
  turn that dies on a model error needed no change: both are non-zero exits, which already raise
  with the stderr tail attached.

## [0.31.0] - 2026-09-24

### Added

- **Muse Code (Meta) as an eighth backend — experimental, and the best-verified of the three.**
  `muse_ask`, `muse_continue` and `muse_status`, plus `muse` workers in `agent_swarm` (aliases `meta`,
  `muse-code`) and watch mode. Muse needs a paid plan or `META_API_KEY`, which the author doesn't have,
  so a real Muse Spark answer has never come through the bridge. Unlike Grok and Kimi, though, muse
  ships a built-in offline `--provider echo`, and with it the whole pipeline was exercised on Muse Code
  1.3.0 rather than read off docs: the JSONL envelope and its single `run_terminal` answer, every argv
  in all three sandbox modes, `--session-id` creating *and* resuming a session, the cross-workspace
  resume refusal, `muse export --last` as the restart-proof continue fallback, the logged-out error,
  and four concurrent runs. `test_muse.py` re-runs all of it against the real binary when muse is
  installed (skipped in CI, which has none), on top of offline unit tests with fixtures copied from
  real output.

  Design choices worth knowing:
  - **On Windows the bridge runs `muse-bin-<version>.exe` directly**, not the installer's `muse.cmd` →
    PowerShell launcher chain. A `.cmd` hands its arguments to `cmd.exe` (the injection class 0.30.3
    fixed), and Windows PowerShell 5.1 started from a PowerShell 7 environment can't load
    `Get-FileHash`, which breaks the launcher's self-update (verified both ways). The cost: calls
    through the bridge don't trigger muse's background self-update; running `muse` yourself does.
  - **The prompt always travels in a file** (`--prompt-file`) — no argument ever carries user text,
    and a prompt starting with `-` can't be read as a flag.
  - **`read-only` switches the write, shell and web tools off** instead of relying on muse's OS
    sandbox, so it holds on every platform — including Windows, where that sandbox needs a one-time
    elevated setup that `muse_status` reports.
  - **`--no-foreign-personal-context` on every run.** By default muse imports Claude Code's personal
    skills and rules, which would include this bridge's own plugin.

## [0.30.3] - 2026-09-24

### Security

- **On Windows, a prompt could run shell commands through the cursor and opencode backends —
  upgrade if you use either there.** Both install as `.cmd` shims (the Cursor installer's
  `cursor-agent.CMD`, npm's `opencode.cmd`), and Windows runs a `.cmd` by handing the whole command
  line to `cmd.exe`, which re-parses every argument: `%var%` and `!var!` expansion, and `&`, `|`,
  `<`, `>` as command separators. Python quotes arguments for the C runtime, not for `cmd.exe`, so a
  prompt that closed a quote and continued with `& <command>` ran that command on the host —
  **before the agent started, so no `sandbox` setting applied**. The prompt can carry text Claude
  read from an untrusted file or page, which is what makes it exploitable rather than theoretical.
  Verified live against both real shims with a harmless payload: the injected command ran on 0.30.2
  and does not on 0.30.3. codex, copilot, kimi, grok and agy resolve to real executables and were
  not affected in practice.

  Two defences, since correct escaping for `cmd.exe` is only possible for some inputs (Rust's fix
  for the same class, CVE-2024-24576, refuses the rest):
  - **The shims are bypassed.** opencode's npm shim is resolved to the native `opencode.exe` it wraps,
    and cursor is launched as the `node.exe index.js` its own PowerShell launcher would pick, with the
    environment that launcher sets. Same program, no `cmd.exe`.
  - **Whatever is left is refused, not run.** `proc_tree.check_args` rejects any `cmd.exe`
    metacharacter bound for a `.cmd`/`.bat` with an error that names the backend's `*_BIN` override.
    It runs inside `run_captured` and the new `proc_tree.popen`, every direct `subprocess.Popen` in
    the bridge now goes through `popen`, and an AST test fails the build if a new one doesn't.

  Details in [docs/security.md](https://github.com/SinanTufekci/agent-intern/blob/main/docs/security.md#windows-batch-file-shims-and-the-prompt).

### Added

- **A Claude Code plugin.** This repo is now a plugin marketplace, so
  `claude plugin marketplace add SinanTufekci/agent-intern` then
  `claude plugin install agent-intern@agent-intern` installs the server — through the same unpinned
  `uvx agent-intern`, so updates stay deliberate — plus three skills:
  - **`/agent-intern:second-opinion [--council]`** — sends the diff to a reviewer from another model
    family, or to 2–3 in parallel through `agent_swarm`. It inlines the diff rather than trusting the
    reviewer to read files, because Codex's read-only sandbox currently can't on Windows. Claude
    then checks each finding against the code (agree / disagree / unsure) and ends with a verdict.
    Where the reviewers agree independently, that comes first.
  - **`/agent-intern:image <what to draw>`** — `antigravity_image` with a sensible save path, the
    returned (extension-corrected) path, and a look at the result before calling it done.
  - **`/agent-intern:doctor`** — every `*_status` in parallel, rendered as one ready / not-ready
    table with the next step per backend. The status tools are pre-approved for it, since they spend
    no quota.

  Three tests keep the plugin honest, because skills are prose that nothing else checks:
  every tool a skill names must be registered, `doctor`'s pre-approvals must be exactly the
  `*_status` tools under their plugin-scoped names (derived from the manifests, not hard-coded), and
  the plugin must launch the unpinned published package. The plugin's version joins the release
  version-sync test, since Claude Code only offers a plugin update when that string changes.

## [0.30.2] - 2026-09-24

### Fixed

- **0.30.1 could not start when installed from PyPI.** It introduced `proc_tree.py` — the shared
  process-tree killer every bridge now imports at module level — and never added it to the
  hand-maintained `py-modules` list in `pyproject.toml`, so the wheel shipped without it. Every
  `uvx agent-intern` that resolved to 0.30.1 died on startup with
  `ModuleNotFoundError: No module named 'proc_tree'`, before a single tool was registered. A git
  checkout was unaffected, which is exactly why nothing caught it: the tests import from the repo
  root, where the file exists, and CI installs the repo in editable mode, which reads the same
  directory. Only a clean install sees what the wheel really contains.

  **If uvx cached 0.30.1 for you, it will keep serving that broken copy** — the recommended install
  never auto-upgrades. Run `uvx agent-intern@latest` once, then restart Claude Code.

  Three guards, because the first one alone would still have let this through:
  - `test_every_runtime_module_is_listed_in_py_modules` compares `py-modules` against the non-test
    modules on disk, so a new root module fails the suite until it is packaged.
  - A new `package` CI job builds the wheel, installs it into a clean venv and imports the server
    from outside the checkout — the same thing `uvx` does.
  - `publish.yml` runs that same import as the last step before the PyPI upload, so a wheel that
    can't start can't be published.

### Added

- **Listed in the official [MCP Registry](https://registry.modelcontextprotocol.io/)** as
  `io.github.SinanTufekci/agent-intern`. A new `server.json` describes the package, and
  `publish.yml` gains a job that publishes it after each PyPI upload (GitHub OIDC, no stored
  token). The registry proves ownership by finding an `mcp-name:` line in the README PyPI renders,
  and `test_version_is_the_same_everywhere_a_release_writes_it` keeps that line, `server.json`,
  `pyproject.toml` and `server.__version__` in step.

### Changed

- **The README is short now — about 190 lines instead of 1,700.** It leads with what the bridge is
  for, a one-line install (`claude mcp add -s user agent-intern -- uvx agent-intern`), the watch-mode
  GIFs and a one-table backend comparison. Everything it used to hold moved, unabridged, into
  [`docs/`](https://github.com/SinanTufekci/agent-intern/blob/main/docs/README.md): setup, the tool
  reference, backends in depth, watch mode & swarm, security, the FAQ, and status & caveats. Its
  images now use absolute URLs, so they render on PyPI too — they never had.
- **The header animation shows all five verified backends.** opencode joins Antigravity, Codex,
  Copilot and Cursor, and the old "all 4 done" became "all 5 done". A few stale counts went with it:
  the setup guide now says 24 tools (not 21), `agent_swarm` spans six backends (not five), and the
  architecture diagram shows all seven CLIs.

## [0.30.1] - 2026-09-15

### Fixed

- **Every backend's timeout was a suggestion, not a deadline — reported from the outside in
  [#4](https://github.com/SinanTufekci/agent-intern/issues/4) by
  [@david-aicoach](https://github.com/david-aicoach).** A bridged CLI does its real work one or two
  process generations below the PID we hold (an npm `.CMD` shim on Windows, a node entrypoint
  exec'ing a compiled binary on POSIX, plus whatever the agent's own shell tool spawns). Killing only
  the top PID does not stop the work, it orphans it — and the two platforms then fail differently:
  on POSIX the call returns on schedule while the real worker keeps running and burning quota, and on
  Windows the call never returns at all, because the orphan still holds our stdout pipe and
  `subprocess.run(timeout=...)` re-reads it after killing. The reporter caught the POSIX half live: a
  single `codex_ask` left a `zsh -c` wrapper, the node `codex` entrypoint and the compiled
  `aarch64-apple-darwin` binary all alive well past `timeout_s`, needing a manual `kill -9` on all
  three.

  **This project had already diagnosed this bug and then failed to generalise the fix.** 0.30.0 found
  it while building the opencode bridge, measured it with a stopwatch (a 270 s timeout returning at
  396 s), wrote `_kill_tree` and pinned it with tests — for that one bridge, because that is where it
  showed up. The other seven spawn paths kept the broken shape, and the suite stayed green the whole
  time. So the fix here is not a new idea; it is the 0.30.0 idea, finally applied everywhere:

  - New `proc_tree.py` holds the one implementation — `kill_tree()` (`taskkill /F /T` on Windows, the
    `start_new_session` process group elsewhere, then a plain kill that can be trusted to have run)
    and `run_captured()`, a drop-in for `subprocess.run(capture_output=True, timeout=...)` that reaps
    the tree *before* reading the pipes. That ordering is the fix, not a detail of it: reading first
    is the read that never returns.
  - **27** call sites across `codex`, `copilot`, `cursor`, `grok`, `kimi`, `opencode`, `server` and
    `swarm` now go through it — the ask paths, the watch/streaming paths, and the `--version` /
    `models` / `status` / `/usage` probes, which are real CLI invocations too. `opencode_bridge`'s own
    `_kill_tree` became a thin delegation, so there is one copy rather than two drifting ones.
  - The bare `proc.wait()` that followed each `proc.kill()` is now bounded: a survivor costs the
    caller 15 s, never their whole session.

  Three source-level guards keep it fixed, because the original miss was not a coding error but an
  un-enforced invariant: no module may call `subprocess.run(timeout=...)`, none may call `proc.kill()`
  directly, and every `run_captured` call must pass its bridge's `**_spawn_kwargs()` — without
  `start_new_session` the POSIX `killpg` would signal *our own* process group and take out the server.
  Alongside them, a live regression test reproduces the reported shape with real processes: a child
  that spawns a grandchild outliving the deadline, asserting the grandchild is dead rather than merely
  disowned. `test_proc_tree.py` was also added to the CI matrix's explicit file list — CI names its
  test files one by one, so a new file is otherwise silently never run.

## [0.30.0] - 2026-09-08

### Added

- **A seventh backend, and the first one that needs no subscription: opencode.** `opencode_ask`,
  `opencode_continue` and `opencode_status`, plus `agent_swarm` and watch-mode support (21 tools ->
  24). [opencode](https://opencode.ai/) is SST's open-source terminal coding agent; `opencode run
  --format json` runs a prompt non-interactively and writes NDJSON events to stdout, so the answer is
  read straight from the stream like Codex's and Cursor's.

  What makes it worth its own slot is not another model family — it is that **it answers with zero
  credentials configured.** opencode ships free hosted models under its own provider
  (`opencode/*-free`), so for the first time in this project a backend's *answer path* could be
  verified without holding a subscription. Every claim in the bridge is therefore observed on
  opencode 1.18.29 rather than inferred: the round-trip, the session id resume, the per-directory
  `-c` scoping (the same `-c` from a different directory starts a fresh session, not a resume), the
  `Session not found` failure, the unknown-model error envelope, and the `opencode models` /
  `providers list` output the status view parses. Grok and Kimi remain
  [unverified](https://github.com/SinanTufekci/agent-intern/blob/main/docs/backends.md#experimental-backends); this one is not.

  Where the flags could not be observed they were **read off opencode's own source** rather than its
  docs: it ships as a compiled Bun binary whose bundle still embeds the JS, so the `run` command's
  argv parser, its event writer and its permission resolution were read from the implementation and
  then confirmed by executing them. That is how the prompt turned out to be POSITIONAL (and joined
  with `j["--"]`, which is why the bridge passes it after a `--` separator, so a prompt starting with
  `-` can never be parsed as a flag).

- **A `sandbox` that is agent-enforced but, unlike grok's, identical on every platform.** opencode's
  permission set is a config value, not a CLI flag, so the bridge sets `OPENCODE_PERMISSION` per run.
  Two facts read off the bundle and then confirmed live make that a real gate rather than a
  suggestion: in headless `run` a permission that would prompt is **auto-rejected**
  (`if (auto) reply("once") else { println("...auto-rejecting"); reply("reject") }`), so "ask" means
  "deny" and no call can wedge on an invisible dialog; and the config policy is merged **last** into
  every built-in agent (`merge(defaults, agent_specific, fromConfig(config.permission))`), so the
  bridge's policy overrides the agent's own rules. The second point is what rules out the obvious
  shortcut: opencode's `plan` agent is described as read-only but leaves `bash` **allowed**, so
  `--agent plan` would have been a fence in name only.

  `read-only` (the default) denies `edit`, `bash`, `task`, `external_directory`, `webfetch` and
  `websearch` and keeps the read/search tools with `.env` denied; `workspace-write` keeps opencode's
  own defaults inside the run directory and hard-denies `external_directory`, so leaving the
  workspace is refused rather than asked; `danger-full-access` is opencode's own `--auto`. One
  footgun is deliberately designed around: opencode **silently ignores** an `OPENCODE_PERMISSION`
  value it cannot parse (a debug-level warning, then no restrictions at all), so the policy is built
  as a dict and `json.dumps`-ed, never hand-formatted, and a test asserts the round-trip.

  Both modes were then A/B'd live with one prompt ("create written.txt containing HELLO") against the
  same free model: under `workspace-write` it answered `DONE` in 428 s and the file was there; under
  `read-only` it wrote nothing at all, spending the whole 630 s budget retrying tools it had been
  denied. That second outcome is also why both fenced modes deny opencode's `doom_loop` retry guard —
  its default would already be rejected in headless mode, but a user config that allowed it could
  otherwise turn a fenced run into an unbounded loop.

### Fixed

- **`agent_swarm` would have reported opencode workers as broken when they were merely slow.** The
  swarm shares one `timeout_s` across every backend and defaults it to 180 s — correct for
  Codex/Copilot/Cursor, and wrong for a backend whose free models were measured end-to-end at 152,
  161, 163, 166, 214, 260 and 428 seconds. Roughly half of those would have been killed mid-answer,
  and the swarm would have blamed the worker. An opencode worker is now given at least the same
  300 s its own tools use; the budget is only ever raised, never lowered, so an explicit generous
  `timeout_s` still wins and a paid model just finishes early. The timeout message names the cause
  and the fix now, instead of reporting a bare elapsed number.

- **A headless-timeout hang on Windows, found by building this backend and reproduced with a
  stopwatch.** `opencode` on `PATH` is npm's `opencode.CMD` shim, so the real `opencode.exe` is a
  *grandchild* of the bridge's process. `subprocess.run(timeout=...)` kills only the direct child and
  then — on its Windows branch — calls `communicate()` again, re-reading a pipe the surviving
  grandchild still holds open. Measured: a 270 s timeout returned after **396 s**, and only because
  the orphan was killed by hand; otherwise the call never comes back and the orphan keeps burning
  quota.

  That matters more here than it would elsewhere, because opencode's free models are queue-scheduled
  and genuinely slow (**152 s, 214 s and 260 s** measured for one-word answers), so the timeout is a
  path users take rather than a theoretical edge. The opencode bridge therefore runs its blocking
  path through the same `Popen` machinery as watch mode — one implementation, one output format, no
  `subprocess.run` timeout anywhere — and kills the whole process tree (`taskkill /T` on Windows, the
  process group elsewhere) before returning. `timeout_s` also defaults to **300** here rather than
  the usual 180. Two tests pin it: one asserts the timeout kills the tree, and one fails the build if
  the blocking path ever reaches for `subprocess.run` again.

## [0.29.1] - 2026-09-03

### Fixed

- **The startup update notice told most users to run a command they have no repo for.** The bridge
  announces an available update in two places, and they disagreed. The `bridge version` row in
  `*_status` — the notice a user actually sees, in chat — said `upgrade: uvx agent-intern@latest`.
  The startup warning said *"Update with `git pull` in the repo"*, which is the **source** install
  only; the README's recommended path is `uvx agent-intern` from PyPI, where there is no repo and no
  `git pull` to run. One codebase, two update notices, two different commands, and the wrong one
  aimed at the majority.

  The startup warning now names the uvx upgrade first and `git pull` second, for source installs.
  Both existing tests asserted `"git pull"` and nothing else, so the suite was actively defending the
  wrong advice — the same shape as 0.28.0's `--skip-git-repo-check` bug, where the test pinned the
  defect in place. They now assert the uvx command, and a new guard pins the two notices **to each
  other** rather than to a literal spelled twice, so the next edit to either one cannot silently
  reintroduce the drift.

- **Nobody was hearing about updates at all, correct command or not.** Fixing the wording exposed the
  bigger problem: of the two places a new release is announced, only one can reach a person. The
  startup warning goes to **stderr**, which lands in the host's logs — the model never sees a
  server's stderr, so Claude cannot mention what it was never shown, and a user would have to go
  read `/mcp` logs to find it. The `*_status` row *does* reach the model, because it rides back as a
  tool result — but only when something calls `*_status`, which in ordinary use may be never.

  That leaves a user on the recommended install — `uvx agent-intern`, which pins to its cached
  version and deliberately does **not** auto-upgrade — with no realistic way to learn an update
  exists. The `instructions` block now closes the loop from the other end: when a `*_status` call
  reports a newer release, the host is told to relay it to the user in one line with the upgrade
  command. It uses the one channel that already works rather than adding a new one; notably it does
  *not* staple the notice onto ordinary tool results, which would corrupt the validated JSON that
  `antigravity_ask(schema=...)` returns.

## [0.29.0] - 2026-09-03

### Changed

- **The server now tells the host model to OFFER delegation, instead of waiting to be asked.** The
  `instructions` block every MCP client injects into its model's context described *when* delegation
  fits and stopped there, which is a passive framing: it answers "may I?" but never prompts "should
  I?". The practical result was that the bridge stayed invisible unless the user remembered it
  existed and asked by name — six CLIs and a paid subscription behind them, reached only on demand.

  The block now instructs the host to propose it in one line before starting a qualifying task, name
  the backend and the reason, and **ask** — the user is paying for these plans, so a delegation they
  never hear about is one they can never take. Two triggers were added alongside the existing ones,
  because they are the cases that most reward a sub-agent and are easiest to miss: **bulk mechanical
  work** (a rename across 30 files, boilerplate, a first-pass port), which is cheap for a sub-agent
  and expensive in the host's context, and a **second opinion on a risky diff or design call**, where
  one model family's blind spot is the entire risk.

  The consent and anti-nag guardrails are part of the same change, not a footnote. The host is told
  to ask **once per task, never once per turn**, to drop the subject for the rest of a task it was
  declined on, and to delegate without asking only for images (the one thing it cannot do itself) or
  where the user has already standing-approved that kind of work. It is also told explicitly *not* to
  offer on a two-tool-call job, on work leaning on context only the conversation has, or where the
  ~10-30s round trip costs more than doing it — a suggestion on every task is nagging, not help.

  A guard test pins both halves, since each one alone is its own failure mode: "offer" without the
  guardrail becomes a per-turn pitch or quota spent silently, and the guardrail without "offer" is
  the old passive behaviour back again. MCP instructions are guidance rather than an enforced rule,
  so the README's FAQ now also carries a **`CLAUDE.md` snippet** for anyone who wants this reliably
  proactive — or, with the sentence reversed, reliably off.

## [0.28.1] - 2026-09-03

### Changed

- **Re-verified against agy 1.1.25 (from 1.1.20) — five releases, no plumbing change, but the model
  catalog moved in both directions.** `VERIFIED_AGY_VERSION` → `(1, 1, 25)`, so `antigravity_status`
  stops reporting the installed agy as *"newer than verified"*.

  Everything the bridge actually depends on still holds, re-checked live on Windows:
  `antigravity_ask` round-tripped through the real argv on both the default-model path and an
  explicit `--model`, agy's `--output-format json` object still carries
  `conversation_id` / `status` / `response`, `agy models` still emits `<slug>\t<label>`, the `/usage`
  quota table still parses into per-family rows, and the JSONL transcript read path still resolves.

  The drift was data, not code:

  - **`gemini-3.8-flash` arrived and took the default.** All three effort variants
    (`gemini-3.8-flash-{low,medium,high}`) are live, and a bridge call passing no `model` at all now
    answers as Gemini 3.8 Flash. agy's changelog scopes the new family to *"when connecting with a
    `GEMINI_API_KEY`"*, but it is in the catalog on ordinary AI Pro browser auth too, and
    `--model gemini-3.8-flash-high` round-tripped clean.
  - **The entire `gemini-3.5-flash` family was dropped, and no changelog entry mentions it.** 1.1.22
    was still naming 3.5 Flash in a fix note, so this is the same class of silent catalog change as
    the 1.1.11 TSV break — every `gemini-3.5-*` example in these docs had quietly become a guaranteed
    rejection for anyone who copied one.

  Nothing broke, because `validate_model` reads the live list rather than a baked-in one. The two
  guard tests added after the last catalog drift are what caught this, one per direction:
  `test_documented_model_slugs_still_accepted_by_live_agy` failed on the dropped 3.5 slug and
  `test_live_agy_model_families_are_all_documented` failed on the undocumented 3.8 family. Docstrings,
  the README model list, and `DOCUMENTED_AGY_MODELS` now name 3.8 and no longer name 3.5.

  Also recorded, though nothing had to move. Two upstream fixes in this range landed directly on
  shapes this bridge relies on, and both moved *toward* it: **1.1.23** fixed subcommands such as
  `models` hanging on an inherited, unclosed stdin — precisely the hang `list_agy_models` has always
  spawned with `stdin=DEVNULL` to dodge, so that workaround is now belt-and-braces rather than
  load-bearing (it stays, for older agy) — and **1.1.24** fixed headless runs with piped
  stdout/stderr hanging *on exit* by setting `FD_CLOEXEC`, which is the shape of every call this
  bridge makes (`capture_output=True`) and was a live timeout risk absorbed until now only by the
  subprocess timeout. One false alarm to know about: agy leaves an **empty conversation directory**
  behind when it self-updates (no transcript, just empty `.user_uploaded/` and `scratch/`), and
  `antigravity_status` reports it as `newest transcript [!!]`; the read path is fine, and the next
  real call writes a transcript and turns the row green.

  Not adopted, and not exercised beyond confirming agy still lists them: 1.1.22's `/model <name>`,
  1.1.21's `/voice` and status-line `cost` field, and the `always-proceed` permission mode. The
  bridge's `--dangerously-skip-permissions` posture is unchanged.

## [0.28.0] - 2026-08-25

### Fixed

- **`codex_continue` failed outside a git repository.** `codex exec resume` enforces codex's
  trusted-directory check exactly like a fresh run, and `build_args` passed `--skip-git-repo-check`
  only on the fresh path — on the reasoning that resume inherits the session's recorded cwd and
  sandbox. A continue in a plain directory therefore died with *"Not inside a trusted directory and
  --skip-git-repo-check was not specified"*, moments after the fresh ask that created that very
  session had succeeded. It only bit outside a git repo, which is why hermetic tests and everyday use
  inside a project never caught it — and the test covering that argv actively asserted the flag was
  absent, so the suite was defending the bug. `codex exec resume --help` lists the flag; the fix is
  the supported one. Verified live on codex 0.149.1: ask then continue in a non-git workspace both
  answer.

### Added

- **The bridge now surfaces commands codex's sandbox refused.** Re-verifying against **codex 0.149.1
  / Windows** found that every command is rejected under *both* `read-only` and `workspace-write`
  (down to `pwd`) with `rejected: blocked by policy` — codex's policy engine cannot classify the
  `pwsh -Command <...>` wrapper codex itself builds. Shell commands are how codex reads files, so a
  sandboxed run sees nothing of the workspace **and answers anyway**: asked for the version in a
  local `pyproject.toml` declaring `0.27.0`, it web-searched and returned `1.2.0` from an unrelated
  GitHub repository (another run: `0.1.0`); with the sandbox off, `0.27.0`. Exit 0 and a full `-o`
  file every time. Known upstream (openai/codex #40060, #38886) and not local — this machine's
  `config.toml` carries no exec policy.

  A CLI that reports success cannot be fixed from here, but it should not be laundered either, so any
  answer whose run had commands refused now carries a visible `[agent-intern] WARNING` naming the
  count and the sandbox. It **appends rather than raises**: under `read-only` a model that tries to
  write is supposed to be blocked, and that run's answer is fine — the problem was never the refusal,
  it was the silence.

### Changed

- **Closed the standing cursor verification gap, on the same cursor-agent 2026.07.23.** The bridge
  shipped saying a live agent turn could not be re-verified there — the Cursor account was at its
  usage limit — so the run path was confirmed only structurally. It has now been exercised
  end-to-end: an ask read a workspace file and answered from it, a continue resumed the pinned chat
  and recalled it, and a `read-only` run refused to write ("I'm in Ask mode … I can't create or write
  files") with no file created, so cursor's agent-enforced mode holds in practice and not just in
  `--help`. Every model id the docs name still validates; the catalogue has grown from 193 ids to 204
  with no CLI release, which is why `cursor-agent models` stays the only current answer.

- **Re-verified codex on 0.149.1 (from 0.144.1) and copilot on 1.0.80 (from 1.0.69).** Badges bumped.
  Neither CLI self-updates, so nothing broke on an existing install — the exposure was to anyone
  installing today. codex 0.147.0 removed `codex exec --full-auto`, which this bridge never passed.
  For copilot the one entry that could have reached the bridge was 1.0.71's *"reject malformed
  `--allow-tool` and `--deny-tool` patterns"*, since read-only mode **is** a pair of `--deny-tool`
  patterns: re-verified live that they still parse, that a workspace read answers, and that a write
  is still refused. 1.0.79's BREAKING `allowDevToolCaches` → `allowDevToolAccess` rename is a config
  key this bridge never reads.


## [0.27.0] - 2026-08-25

### Added

- **`plan=True` on `antigravity_ask` / `antigravity_continue` — the first Antigravity restriction
  that actually holds.** It maps to agy's `--mode plan` (1.1.12+): agy investigates and writes an
  implementation plan into its own directory instead of editing files or running commands, while
  file reads keep working. That combination is what makes it worth having — `--sandbox` and 1.1.3's
  headless permission gate both restrict by breaking the run, and this one doesn't.

  Verified on agy 1.1.20 through the bridge's own code path, **with a control**, because "no file
  appeared" proves nothing on its own: the identical prompt — run `cmd /c echo SHELLRAN >
  <absolute path>` — **executed and created the file** on a normal call, and created nothing under
  `plan=True`, which answered with a plan document. It holds even though the bridge still passes
  `--dangerously-skip-permissions`, and even when the prompt insists ("do it now", "do not plan it").

  Three things it deliberately is not:
  - **Not an OS boundary.** It constrains agy's agent loop, so it is agent-enforced like Copilot's
    and Cursor's modes. Treat it as a strong default for "read this repo, don't touch it", not as a
    boundary against a hostile prompt — `codex_ask(sandbox="read-only")` is the real one.
  - **Not silently best-effort.** Below agy 1.1.12 `--mode` parses and is then ignored in print mode,
    so a plan request there would return a fully-empowered run reporting success. The bridge
    **refuses** instead. Every other version gate here degrades to a lesser-but-safe path; a
    restriction cannot.
  - **Not compatible with the slash-command shield.** agy disables plan mode when
    `--disable-slash-commands` is present (it warns, then runs unrestricted), so the bridge drops
    that flag for plan calls and enforces the equivalent client-side: a prompt whose first token is a
    single-segment slash command is rejected up front, while a POSIX path like `/etc/hosts …` still
    passes. `AGY_BRIDGE_ALLOW_SLASH_COMMANDS=1` opts out, as it already did.

  Not wired into `agent_swarm` or `antigravity_image` yet: the swarm's task schema is shared across
  six backends, and image generation exists to write a file.

- **`agent_swarm` honours `sandbox` on Antigravity workers.** Every other backend took a per-task
  `sandbox` policy and Antigravity dropped the key on the floor, so
  `{"backend": "agy", "sandbox": "read-only"}` described a fenced worker and ran an unrestricted one.
  Now `"read-only"` maps to plan mode, `"danger-full-access"` names the unrestricted posture out
  loud, and `"workspace-write"` raises rather than implying a write scoping agy does not have.

  Verified live on 1.1.20 in the parallel isolated-HOME path — which builds its own argv instead of
  going through `_run_agy`, so plan had to be threaded through all four worker functions — with both
  workers in one swarm running the same `cmd /c echo RAN > <absolute path>`: the fenced worker
  created nothing and returned a plan, the unfenced one created its file. The version gate and slash
  guard run at task-normalization time, so a bad request fails the swarm up front rather than N calls
  in.

  **An omitted `sandbox` still leaves an Antigravity worker unrestricted**, unlike every other
  backend. Flipping that default would silently turn existing file-writing swarm tasks into plan
  documents, so it is left alone and documented instead.

- **`schema` on `antigravity_ask` / `antigravity_continue` — structured output instead of prose.**
  Pass a JSON Schema (an object, or its JSON text) and the tool returns agy's validated
  `structured_output` as JSON text, via agy 1.1.8's `--json-schema`. The schema goes across as inline
  argv rather than a temp file, so there is nothing to quote and nothing to clean up. `response` on
  the same run is deliberately NOT used as a fallback: verified on 1.1.20 that it carries the model's
  raw emission plus agy's internal `toolAction` / `toolSummary` keys, and sometimes a line of prose
  ahead of the JSON. A run that yields no structured output raises, since the caller is about to
  parse what comes back. Gated on `supports_json_output()` — 1.1.8 shipped `--json-schema` and the
  result object together — and refuses below it rather than silently answering in prose.

  **Read the caveat before using it for a judgment.** agy fills the schema in a finishing pass that
  does not reason about the content again, so a field the turn never established is guessed from the
  schema's shape. Classifying "this broke my build and wasted my whole afternoon" with
  `enum: ["positive","negative"]` returned **positive** in 3 runs of 4; reversing the enum to
  `["negative","positive"]` returned **negative** in 2 of 2. Adding a `reason` field did not help —
  it came back "Completed sentiment classification task." Asking the prompt to state the verdict and
  why, with the original biased enum, was correct 3 of 3. Use `schema` to shape an answer the turn
  has already produced; don't delegate the thinking to it. Documented in the tool docstring and the
  README.

- **A guard test for the drift that got through.** `test_documented_model_slugs_still_accepted_by_live_agy`
  only ever noticed a model agy *dropped*, which is why a whole new model family and a moved default
  sailed past a fully green suite. `test_live_agy_model_families_are_all_documented` now fails when
  `agy models` offers a family the docs don't mention. It compares families rather than slugs, since
  the docs deliberately name only the `-high` variant of each, and skips where agy isn't installed so
  CI stays green.

### Changed

- **Re-verified against agy 1.1.20** (was 1.1.12), so `VERIFIED_AGY_VERSION` moves to `(1, 1, 20)`
  and the startup/status "newer than verified" warning stops firing on a current agy. No code change
  was needed: ask and continue both round-tripped through the real argv, the `--output-format json`
  object still carries `conversation_id` / `status` / `response`, `agy models` still emits
  `<slug>\t<label>`, the `/usage` quota table still parses, and every version gate resolves true.

  Two upstream changes moved *toward* the bridge rather than away. **1.1.18** made a valueless `-p`
  and a stray trailing argument hard errors — exactly the mis-parse `_agy_base_args`' ORDER MATTERS
  note exists to avoid, now enforced by agy instead of failing silently (re-verified with a prompt
  whose first character is a dash). And print-mode **exit codes got honest in both directions**:
  1.1.18 made a dropped agent stream exit non-zero instead of reporting a clean success with an empty
  response, while 1.1.20 stopped treating benign tool errors and permission denials as fatal. The
  bridge raises on any non-zero exit, so both sharpen a signal it already trusted.

- **Docs: agy's default model moved to `gemini-3.7-flash-high`.** agy grew the `gemini-3.7-flash`
  family and put the default on it, so an untouched install no longer runs the
  `gemini-3.6-flash-high` that every docstring, the README, and the tool help all named. Verified on
  a throwaway profile with no `settings.json` at all. Nothing broke — `validate_model` reads the live
  `agy models` list rather than a baked-in one — but a caller reading the tool docs was reasoning
  about the wrong model, and the README badge was staler still at 1.1.10.

## [0.26.0] - 2026-08-13

**Two new backends — and both are unverified.** Grok Build (xAI) and Kimi Code (Moonshot) join
Antigravity, Codex, Copilot and Cursor, taking the server from four backends to six and from fifteen
tools to twenty-one. Neither has ever completed an authenticated round-trip, because I hold neither
subscription. They ship anyway, clearly labelled, because a bridge nobody can install is a bridge
nobody can verify — and because the parts that historically break are pinned down live.

**If you have a Grok or Kimi subscription, please
[file one verification issue](https://github.com/SinanTufekci/agent-intern/issues/new?template=backend_verification.yml).**
Even a single confirmed checkbox closes a gap I cannot close myself.

### Added

- **🧪 Grok Build backend** (`grok_ask`, `grok_continue`, `grok_status`), bridging xAI's
  [Grok Build](https://docs.x.ai/build/overview) CLI, plus **full `agent_swarm` and watch-mode
  support** — the first experimental backend to get either.

  Its flag surface is on unusually firm ground for an unverified bridge: grok-build is
  [open source](https://github.com/xai-org/grok-build), so every flag was read off the real clap
  definitions in `crates/codegen/xai-grok-pager/src/app/cli.rs`, confirmed against a live
  `grok --help`, and then **every argv the bridge can construct was executed against grok 1.0.3 and
  observed to parse** (all three sandbox modes, `-r`, `-c`, `-m`, and the streaming form). What
  stopped is the auth wall, not a flag error.

  Design notes:
  - **Resume is deterministic and needs no state file.** `--output-format json` returns the
    `sessionId` alongside the answer, so the bridge pins it and resumes with `-r <id>`; when that
    in-memory pin is gone it falls back to `-c`, grok's own "most recent session for this cwd". So
    continue survives a server restart without ever parsing grok's opaque SQLite session store —
    simpler than the Codex and Cursor equivalents. `-s/--session-id` is deliberately never passed:
    on 1.0.3 it *creates* a session with a chosen UUID rather than resuming one.
  - **Auth and model validation are free.** `grok models` answers while logged out (exit 0, printing
    `You are not authenticated.` and the catalogue), so it serves as both the auth probe and the
    model list at no quota cost. This matters more than it sounds: grok checks **auth before it
    validates `--sandbox` or `-m`**, so an unvalidated typo would surface as a misleading
    "Not signed in". The bridge therefore validates both client-side.
  - **Update suppression uses `GROK_DISABLE_AUTOUPDATER=1`, not `--no-auto-update`.** That flag is
    `hide = true` in grok's clap definition and absent from `--help`; betting every call on an
    undocumented flag is how a silent CLI update takes the whole bridge down. An unknown env var is
    merely ignored.
  - **A `PATH`-miss fallback to `~/.grok/bin`.** grok's installer appends its directory to the *user*
    PATH, and that change never reaches an already-running MCP server — so a bare `which` lookup
    would fail for exactly the user who just installed it.
  - **No `GROK_HOME` isolation in swarm workers**, unlike the agy ones. grok mints a fresh session per
    headless run (verified: concurrent `grok -p` calls don't deadlock on `~/.grok`'s locks), and
    isolating `GROK_HOME` would *hide* `auth.json`, which lives inside it — issue #2's failure mode,
    on every platform rather than just macOS.

  ⚠️ **Sandbox caveat.** Grok is the only backend besides Codex with a real OS sandbox, but it is
  Landlock (Linux) and Seatbelt (macOS) only; xAI's docs state that where it cannot be applied grok
  "logs a warning and continues without enforcement" — i.e. **on Windows `--sandbox read-only` is
  silently unenforced**. So `read-only` also passes a `--tools` allowlist
  (`read_file,list_dir,grep,glob,web_search,web_fetch`) and `--no-subagents`, which are agent-enforced
  and hold everywhere. An allowlist rather than a denylist deliberately: a future grok that adds a
  write tool then fails safe. Every mode passes `--always-approve`, because grok's headless mode does
  *not* self-approve (unlike agy and Kimi) and no human is present to answer a prompt.

- **🌙 Kimi Code backend** (`kimi_ask`, `kimi_continue`, `kimi_status`), bridging Moonshot's
  [Kimi Code](https://github.com/MoonshotAI/kimi-code) CLI (Kimi K2 family). Verified as far as an
  unauthenticated kimi 0.29.1 allows: the flag surface, that `-p` **rejects** `--auto` and `--yolo`
  (print mode already self-approves, so the bridge passes neither), the logged-out failure
  (exit 1, `No model configured`), and the `~/.kimi-code/` layout. Continue uses Kimi's per-directory
  `-c`, so there is no id to capture and no restart problem. `model` is a lenient pass-through —
  Kimi has no `models` command, and aliases are user-defined in `config.toml`.

  **`agent_swarm` and watch support are deliberately scoped out** until a live round-trip confirms
  Kimi's `stream-json` envelope. Stacking an unverified dependency on an unverified backend produces
  two bugs that mask each other.

  ⚠️ **Kimi has no sandbox and no `sandbox` argument.** Print mode auto-executes every tool call with
  no approval gate — the same posture as agy. Trusted prompts on trusted content only.

- **A verification issue template**
  ([`backend_verification.yml`](.github/ISSUE_TEMPLATE/backend_verification.yml)) turning "please test
  this" into a checklist of the specific unproven claims, so a reporter can tick what they actually
  observed and skip the rest. The first box — *a fresh ask returned a real answer* — is the one that
  matters most, and takes about a minute.

- **110 new offline tests** (88 in `test_grok.py`, 22 in `test_kimi.py`), both wired into CI. They pin the argv
  the bridges build and the response shapes they parse; the argv half is live-verified, and the
  parsing half is precisely what a community report will confirm or refute. Suite total: 607 passing.

### Changed

- **The server's MCP instructions now name six backends**, flag the two experimental ones explicitly,
  and tell the host model to run their `*_status` first and report a failure plainly rather than
  retrying blindly — the routing guidance a model can't infer from tool schemas.
- **The swarm's backend badge lookup is data-driven** (`BACKEND_BADGES`) instead of a ternary chain,
  so adding a backend no longer means editing the same expression in two embedded HTML pages.
- **`agent_swarm`'s unknown-backend error now lists the valid backends from one constant**, rather
  than a hand-maintained sentence that had to be edited in lockstep.

### Notes

- **xAI's headless docs are already stale on 1.0.3.** They use `-m grok-build` in their examples; the
  live default model is `grok-4.5`, and `grok-build` is not in `grok models` output at all. Recorded
  because it is a fair warning about what else in those docs may not match the shipped binary — the
  same class of drift that has broken the agy backend twice.

## [0.25.1] - 2026-08-12

A packaging release: **no runtime behaviour changes**, nothing about how the bridge drives
agy/codex/copilot/cursor is different. It exists because the fix below only reaches anyone
once it is published.

Prompted by reviewing the [2026-07-28 MCP specification](https://modelcontextprotocol.io/specification/2026-07-28/changelog)
against this server. The spec itself is a non-event here — the breaking changes (sessions,
the `initialize` handshake, SSE resumability) all live in the Streamable HTTP transport,
this server speaks stdio where `server/discover` is defined as a backwards-compatibility
probe, and the newly deprecated Roots / Sampling / Logging features were never used (the
only `Context` method called is `report_progress`). The review did surface one real hazard,
below.

### Fixed

- **`fastmcp>=2.0.0` had no upper bound, so a stable fastmcp 4 would have silently become
  what every fresh install resolves to.** fastmcp 4 targets the 2026-07-28 spec: it drops
  the 3.x compatibility shims and removes server-side sampling/roots. CI installs unpinned
  (`pip install -e ".[dev]"`), so the breakage would have arrived with no commit of ours in
  between — a green suite one day, an import error the next. Now capped at `<4`. The cap is
  deliberate rather than a `<5` formality: 4.x is exactly the release to opt into after
  verification, not to drift onto. Resolves to fastmcp 3.4.7 today (up from 3.4.2), verified
  across the full ubuntu/macos/windows × py3.10–3.13 matrix.

  The `>=2.0.0` floor is left alone. CI has always resolved the newest fastmcp, so 2.x has
  never actually been exercised — narrowing it is a separate question that deserves its own
  verification rather than a guess.

### Added

- **An `assets` optional extra** declaring `tools/capture_watch_gif.py`'s dependencies
  (Pillow, Playwright). The script — which records the watch-mode GIFs in the README —
  imports both, but neither appeared anywhere in `pyproject.toml`; they survived only as
  hand-installed strays in whichever environment last recorded the GIFs, and any reconcile
  against the declared dependencies removed them. Kept out of `dev` on purpose: Playwright's
  `playwright install chromium` step is a browser download that nobody running the test suite
  needs, and CI installs `".[dev]"`.

### Changed

- **CI actions moved off the Node.js 20 runtime** (`actions/checkout` v4 → v7,
  `actions/setup-python` v5 → v7, across all three workflows). Every job was annotating that
  the runners were force-upgrading them to Node 24. Node 24 landed in checkout v5 and
  setup-python v6, so the minimum fix stops short of current; the intervening majors were
  checked against this repo first — checkout v6's separate credential file is unused here
  (`release.yml` drives the `gh` CLI off `GH_TOKEN`), checkout v7's fork-PR block applies to
  `pull_request_target`/`workflow_run` which this repo does not use, and setup-python v7 drops
  a `pip-install` input nothing sets. `pypa/gh-action-pypi-publish` stays on `@release/v1`,
  which is that publisher's own documented pin.

## [0.25.0] - 2026-08-11

Fixes the two issues reported against 0.23.x. Both come from an assumption that held on
the platform the bridge was developed on and nowhere else.

### Fixed

- **`agent_swarm` antigravity workers always failed with "authentication timed out" on
  macOS** ([#2](https://github.com/SinanTufekci/agent-intern/issues/2)). Every swarm worker
  runs in an isolated `HOME` so agy's per-process state can't collide, and the module
  shipped asserting that auth survives that because agy reads credentials from the OS
  credential store. That is **true on Windows** — Credential Manager is keyed to the user
  session, and `agy models` inside a fake HOME still returns the full list (re-verified on
  1.1.12) — and **false on macOS**, where the login keychain is resolved through `$HOME`.
  Every antigravity worker therefore started a fresh OAuth flow and died at agy's 60 s
  timeout, while `antigravity_ask`, which never touches HOME, kept working. Isolation is now
  conditional:
  - **Proactive probe**, once per process: `agy -p "/usage"` inside a throwaway isolated
    HOME. Free on agy 1.1.11+ (the CLI answers it — no agent turn, no quota, no conversation
    left behind) but unanswerable without working credentials, which is the property being
    tested. Skipped on Windows, where it cannot fail. An ambiguous result (network blip,
    unexpected exit, agy older than 1.1.11) keeps the parallel path rather than costing
    everyone their speedup.
  - **Reactive fallback**, because a probe is a proxy and this one cannot be tested on the
    platform it exists for: any worker failing with an authentication signature latches
    serialized mode for the process and **retries itself** there, so the user still gets an
    answer if the probe was wrong or unavailable.

  Serialized workers run through the same locked single-agent path the non-swarm tools use,
  with `pin=False` so a worker can't claim the workspace's continue slot (`_run_agy` grew the
  flag; codex workers already had it). Covers text and image workers, watched and unwatched;
  a watched serialized worker posts a note explaining the missing live steps, since the step
  feed reads the isolated transcript that no longer exists. `AGY_BRIDGE_NO_HOME_ISOLATION=1`
  forces serialized mode without a probe. **Diagnosed by inspection, not reproduced on a
  Mac** — macOS confirmation welcome on #2.
- **Corrected which agy release broke `model`** ([#3](https://github.com/SinanTufekci/agent-intern/issues/3),
  fixed in 0.24.0 below). The tab-separated `agy models` output was attributed to 1.1.12,
  where the bridge observed it; #3 reports the same rejection on **1.1.11**. The change is in
  no changelog entry, so it is now dated by evidence: guard test green on 1.1.10, reported on
  1.1.11, reproduced here on 1.1.12. Docs only — the parser reads both formats.

## [0.24.0] - 2026-08-11

agy **1.1.12 killed the `model` argument** by making `agy models` machine-readable, and
**1.1.11/1.1.12 made quota readable for free** — so this release is one break repaired and
one capability adopted. Verified live against agy 1.1.12 end-to-end.

### Fixed

- **`model` was rejected on every antigravity tool (agy 1.1.12).** 1.1.12 turned each `agy
  models` line from a bare slug into a tab-separated `<slug>\t<human label>` record
  (`gemini-3.6-flash-high\tGemini 3.6 Flash (High)`). The bridge validated the requested slug
  against whole lines, so **every valid model was refused** with an error that listed the very
  slug it had just rejected: `unknown agy model 'gemini-3.6-flash-high'; expected one of:
  gemini-3.6-flash-high<TAB>Gemini 3.6 Flash (High), …`. Reproduced end-to-end through
  `antigravity_ask` before the fix; `antigravity_ask`/`antigravity_continue`/`agent_swarm` were
  all affected, while calls that omitted `model` were untouched. `_parse_models_output` now keeps
  the first tab field — which reads the old bare-slug format too — and drops fields containing
  whitespace, so a progress line can never enter the accepted-model list. The whole suite stayed
  green through this break because every model test mocked the old format; the new tests pin both
  formats, and the live canary that *did* catch it now passes against 1.1.12.
  - Worth knowing for the next release: 1.1.12's changelog advertises `--output-format json` for
    the `models` and `agents` subcommands, but the **shipped binary has no such flag** (`agy
    models --output-format json` exits 1 with `flags provided but not defined: -output-format`).
    TSV is the only machine-readable form the subcommand has.

### Added

- **`antigravity_status` reports remaining AI Pro quota, and still spends none.** agy 1.1.11 and
  1.1.12 answer read-only slash commands in print mode themselves — no agent turn, no quota, no
  conversation left behind — so the status tool now runs `agy -p "/usage"` and adds a row per
  model family: `quota: Gemini Models [ok] Weekly 100%, Five Hour 100%`. A family at **0%** is
  reported as a problem, since every call against it will fail until its window resets; the tool
  already existed to tell you what will go wrong before you spend a call, and "you are out of
  quota" is the most common such answer.
  - Gated at agy 1.1.11 as a **safety** gate, not a feature probe: below that the same argv is a
    prompt, so a diagnostic advertised as free would quietly spend a call. On older agy the rows
    are simply absent rather than reported as a failure.
  - The probe is the one bridge call that deliberately **omits** `--disable-slash-commands` — that
    flag is what makes agy treat a leading `/usage` as literal text, which would send the prompt
    to the model. A regression test asserts the argv keeps agy's slash handling (and carries no
    permission opt-out).

### Verified

- **The slash shield still holds on 1.1.12.** 1.1.11 replaced the silent fall-through for
  interactive-only commands with an explicit refusal recommending the exact flag this bridge
  already passes (`agy -p "/clear"` → exit 2, *"pass --disable-slash-commands to send /clear to
  the model as literal text"*). Re-verified end-to-end: `antigravity_ask("/clear Reply with the
  single word BRIDGE…")` returned `BRIDGE`. The new read-only command set is why the shield stays
  load-bearing — unshielded, a prompt opening with `/model` gets agy's table, not an answer.
- **The continue path is unaffected by 1.1.12's diagnostics change.** 1.1.12 stopped swallowing
  startup diagnostics into the log file, including the `--conversation` not-found warning this
  bridge can trigger. They go to **stderr**: verified with a deliberately bogus `--conversation`
  that stdout stays a pure JSON result object (exit 0, warning on stderr, agy silently starting a
  new conversation).
- **`--model` is honored in print mode**, re-confirmed the free way on 1.1.12: `agy --model
  gemini-3.1-pro-high -p "/model"` answers `gemini-3.1-pro-high` where a bare `-p "/model"`
  answers the settings.json default. The live slug list is unchanged from 1.1.6.
- `VERIFIED_AGY_VERSION` → `(1, 1, 12)`. Benign wins needing no change: a **Windows** crash
  resolving the conversation transcript path is fixed (the artifact watch mode's `log_uri` points
  at), headless `-p` now settles a choice itself instead of stalling on an unanswerable question,
  and 1.1.11 made retries honor the server's retry delay and stopped an empty credits response
  reading as "Out of credits". `--effort` stays unadopted with a harder reason than before: it is
  not a universal axis — `--model claude-sonnet-4-6 --effort low` fails with *"--effort is not
  supported for model"* — while the gemini slugs already bake the level in. Everything else in
  1.1.11/1.1.12 (Vim editing mode, artifact-viewer polish, plugin enablement, admin controls and
  MCP progress callbacks) is interactive-TUI or agy-as-MCP-*client* work.

## [0.23.1] - 2026-08-05

Hardens the **watch viewer**, the one part of the bridge that opens a network
listener. No behaviour change: watch mode works exactly as before. Found by reviewing a
downstream fork that had disabled the viewer outright in its own deployment — the underlying
observation was right, but disabling it costs the feature, and a Host check does not.

### Security

- **The watch viewer served prompts, answers, and the commands agents ran with no access
  check.** Both HTTP servers (`server.py`'s single-run viewer and `swarm_watch.py`'s swarm
  dashboard) bind `127.0.0.1` on an ephemeral port, but binding is not an access boundary — and
  the server is started lazily and **never stopped**, so one `watch=true` run leaves the port
  open for the life of the process, not just the run. Every request now passes
  `_watch_authorized`, which applies two independent checks:
  - **Host must be a loopback literal** (`127.0.0.1` / `localhost` / `::1`, port ignored; a
    missing Host is refused). This is what closes **DNS rebinding**: a rebound page reaches the
    port under the *attacker's* hostname, so the check rejects it regardless of anything else.
    Names that merely *resolve* to loopback (`127.0.0.1.nip.io`) are refused too.
  - **A per-process token** (`secrets.token_urlsafe`, compared with `hmac.compare_digest`)
    carried as `k` in the query. The Host check cannot stop another local process — it can send
    any Host it likes — but the token can, which matters on shared or multi-user machines. It
    costs nothing in UX because the bridge opens every one of these URLs itself.

  Verified over real sockets against both servers: loopback+token → 200, missing token → 403,
  wrong token → 403, rebinding Host with a *valid* token → 403. The served pages were checked to
  carry the token through every `fetch` they make, so the viewer still polls normally.
- **`/image` now takes its path as a named `p` parameter** instead of "everything after the `?`",
  which the token sharing the query string would otherwise have corrupted. Its allowlist is
  unchanged and was already tight — `_watch_image_allowed` requires an exact match against a
  registered run's image path, so it was never an arbitrary file read.

## [0.23.0] - 2026-08-05

agy **1.1.9 silently broke print mode** for a whole class of prompt, and a
long-standing decoding bug meant **every non-ASCII answer came back mangled on Windows**. Both are
fixed here. Re-verified against agy 1.1.10 and cursor-agent 2026.07.23; codex 0.144.1 and copilot
1.0.69 are unchanged and still correct.

### Fixed

- **agy 1.1.9 executed slash-prefixed prompts instead of answering them.** 1.1.9 made `-p` expand
  slash commands and skills rather than passing them to the model as literal text. A prompt whose
  **first token** names a registered command was therefore run as that command and never reached the
  model. Verified live on 1.1.10 through the bridge: `antigravity_ask("/help")` returned agy's own
  help page. This was more than wrong output — agy's registered set includes **side-effecting**
  commands (`/goal` launches an autonomous long-running task, `/schedule` creates cron jobs), and
  bridge prompts routinely carry text the caller did not author, so an untrusted string beginning
  `/schedule …` would have run it. `_agy_base_args` now appends `--disable-slash-commands`, which
  covers **all six agy argv paths** at once (ask, continue, both watched runners, both swarm
  workers) since they all build on it. Version-gated at 1.1.9 via `supports_disable_slash_commands()`
  — the flag is absent from older parsers, and so is the expansion — mirroring the existing
  `supports_json_output()` 1.1.8 gate. Prompts starting with a POSIX path (`/etc/hosts …`) were never
  affected, matching no command, but that was luck rather than a boundary.
  **`AGY_BRIDGE_ALLOW_SLASH_COMMANDS=1`** opts back in for callers who *want*
  `-p "/my-skill <args>"` to invoke a skill.
- **Non-ASCII answers were corrupted on any non-UTF-8 locale (Windows).** The backends emit UTF-8,
  but the bridge spawned them with bare `text=True`, which decodes with
  `locale.getpreferredencoding()` — cp1254 on a Turkish Windows, cp1252 elsewhere. Every non-ASCII
  answer came back mojibake: `dosyası` arrived as `dosyasÄ±`, exactly
  `'dosyası'.encode('utf-8').decode('cp1254')`. `server.py` (5 call sites), `codex_bridge.py` (4),
  `copilot_bridge.py` (3) and `swarm.py` (4) now spread a `_TEXT` dict of
  `{"encoding": "utf-8", "errors": "replace"}` — the pattern `cursor_bridge.py` already had and the
  other four modules never picked up. `errors="replace"` keeps a stray byte from raising mid-answer.
  A regression test asserts no module reintroduces bare `text=True` in a subprocess call. ASCII-only
  answers were unaffected, which is why this went unnoticed for so long.
- **A leading or trailing banner made the bridge return a raw JSON blob.** `_parse_json_result`
  required stdout to *start* with `{`, so any surrounding chatter dropped the run onto the plain-text
  fallback and handed the caller the whole serialized result object as their "answer". agy 1.1.10
  started printing exactly such a banner — a non-blocking advisory when the same conversation is
  already open in another CLI instance, precisely what `antigravity_continue` and the swarm can
  trigger. The parser now **locates** the first decodable object carrying the contractual `response`
  key, absorbing leading and trailing text. Plain text still answers `None` and still falls back
  unchanged.

### Changed

- **`VERIFIED_AGY_VERSION` → `(1, 1, 10)`**, so `antigravity_status` stops reporting "newer than
  verified". 1.1.10 fixed `--model`/`--effort` being **silently ignored in headless `-p`** (applied
  after model configuration had already initialized, so the run fell back to the persisted/default
  model) — meaning on **1.1.8–1.1.9 the bridge's `model` argument was a no-op**, even though a typo
  was still correctly rejected up front by `validate_model`. Anyone who pinned a model in that window
  was served the default instead. Re-confirmed working on 1.1.10 through the bridge
  (`model="claude-sonnet-4-6"` returned a Claude answer, not Gemini). No bridge change was required.
  Nothing else in 1.1.9/1.1.10 reaches the bridge — the remainder is interactive-TUI, hooks, auth,
  and MCP-*client* work.
- **`cursor_bridge.py` dropped its redundant `text=True`.** Every cursor subprocess already spread
  `_TEXT`, so `text=True` alongside it was a no-op (`encoding` implies text mode). Removing it makes
  the "never bare `text=True`" rule uniform across all five modules and therefore testable.

### Docs

- **Re-verified cursor-agent at 2026.07.23** (badge, requirements, and the Cursor bridge section had
  all still said 2026.07.08, even though `cursor_bridge.py`'s own docstring was bumped in 0.22.1).
  The live menu is now **197 ids**; the README's `sonnet-4-thinking` example is retired and replaced
  with the live `claude-4-sonnet-thinking`. New families the docs hadn't caught up with: Opus 5,
  GPT-5.6 Sol/Terra/Luna, Kimi K3, GLM 5.2. The bridge validates against `cursor-agent models` live,
  so this was documentation rot only — but every rotted example is a guaranteed rejected call.
- agy badge → 1.1.10, and the requirements line now records the behaviour re-verification separately
  from the 1.0.15 state-file layout check.

## [0.22.1] - 2026-07-28

Swept the other three CLIs after the agy work. **codex and copilot needed no code
change; cursor did** — and the documented *model names* had rotted for both cursor and copilot,
which is the agy-1.1.5 failure mode all over again: the bridge keeps working while every example a
caller might copy becomes a guaranteed rejected call.

### Fixed

- **cursor: `validate_model` rejected a form cursor itself documents.** `cursor-agent models`
  enumerates **pre-composed** ids — `claude-opus-4-8-high`, `-xhigh`, `-thinking-max`, each with a
  `-fast` twin — and never the bare `claude-opus-4-8`. But cursor's own `--help` advertises exactly
  that bare id as the base for its bracket syntax (`claude-opus-4-8[context=1m,effort=high,fast=false]`),
  so requiring an exact match blocked a valid call **with no workaround**, which is strictly worse than
  letting a typo through (a typo costs one call and earns cursor's authoritative error). Validation now
  accepts an exact id **or a family base** (a prefix ending at a `-` boundary). It stays tight enough to
  matter: `gpt-5` still fails against `gpt-5.2` (no `gpt-5-` id exists), as do retired names. The known,
  deliberate looseness — a partial prefix like `claude-opus` passes — is documented and tested.
- **cursor: two documented model examples no longer exist.** 2026.07.23 reshuffled the list (193 ids):
  `sonnet-4-thinking` and the bare `claude-opus-4-8` that the README and the `cursor_ask`/
  `cursor_continue` docstrings named are **gone**. They now name live ids (`auto`, `gpt-5.2`,
  `claude-opus-4-8-high`, `composer-2.5`, `cursor-grok-4.5-high`), explain that cursor bakes the effort
  and speed axes into the id, and tell you to check `cursor-agent models` rather than trust an example.
- **copilot: both documented model examples are dead.** Verified live on 1.0.69 — `gpt-5.3-codex` and
  `claude-sonnet-4.6` both return `Model "…" is not available`, and so does GitHub's own `--help`
  example `gpt-5.4`. Only `auto` worked. copilot exposes **no non-interactive model list** (no `models`
  subcommand, and the error names no alternatives), so unlike the agy and cursor bridges this one
  *cannot* validate up front — a bad id costs a real call. The docs now name only `auto`, say plainly
  that the working set is account-dependent and unvalidatable, and steer callers toward omitting the
  argument.

### Added

- **`DOCUMENTED_CURSOR_MODELS` guard test**, mirroring `DOCUMENTED_AGY_MODELS`: it checks every model
  id the docs advertise against the **live** `cursor-agent models` output, so this rot fails a test
  instead of a user's first call. (Skips when cursor isn't installed.)

### Changed

- `cursor_bridge` verified version → **2026.07.23** (from 2026.07.08; cursor self-updated twice during
  this session, 07.09 → 07.23). Everything structural still holds — `create-chat` mints an id, `models`
  lists, `status` reports auth, every flag the bridge passes is still in `--help`, and the
  `chats/<id>/meta.json` `cwd` layout the continue-fallback reads is unchanged.
  ⚠️ **A live cursor agent turn could not be re-verified** — the account hit its Cursor usage limit — so
  the run path is confirmed by structure plus the bridge cleanly surfacing cursor's own limit error,
  not by a completed round-trip.
- **codex 0.144.1 and copilot 1.0.69 need nothing.** Both match the version their bridge was verified
  against, both `*_status` checks pass, and both completed a live ask + continue round-trip with the
  thread carried. Codex names no specific model ids in its docs, so it had nothing to rot.

## [0.22.0] - 2026-07-28

### Added

- **agy 1.1.8 structured print-mode output — the bridge now asks for `--output-format json`.** 1.1.8
  gave `-p` an `--output-format` flag (`text` | `json` | `stream-json`) plus `--json-schema`. Nothing
  was broken by it (see *Changed*), but the `json` format is strictly better than reading bare text,
  so `_run_agy` requests it whenever the installed agy is 1.1.8+. Verified live, the result is one
  object — `{conversation_id, status, response, duration_seconds, num_turns, usage{…,
  cache_read_tokens}}` — and it composes with every flag the bridge passes: a `--conversation`
  continue came back `num_turns: 2` with conversation memory intact, `--model` round-tripped, and
  `--dangerously-skip-permissions` is unaffected.
- **Continue now pins to the conversation agy itself reported.** The real prize in that object is
  `conversation_id`: agy telling the bridge *exactly* which conversation a run used. Previously that
  could only be inferred from `last_conversations.json` — shared state agy rewrites for every session,
  including your own interactive TUI work in the same folder — or from brain-dir mtimes. `_run_agy`
  now records the id per workspace and `_build_agy_args` prefers it when pinning, falling back to
  `last_conversations.json` and then `-c`. **Behavior worth knowing:** on agy 1.1.8+,
  `antigravity_continue` resumes *the bridge's own* last thread in that workspace, where before it
  could land on a conversation you had since started interactively in the same folder. That is what
  the pinning always intended; it can only now be done exactly. The map is process-local, so a
  restarted server simply falls back to the previous resolution order.

### Changed

- **⚠️ Behavior change: a multi-step answer now includes the model's narration.** agy's `response` is
  the *whole turn* — every agent-response step concatenated. The old transcript scrape returned only
  the **last** completed planner response. On a single-step ask the two are identical (verified:
  `'0.21.4'` either way), but on a chatty multi-step run they differ — measured on one run, 297 chars
  (`"I will first count the .py files.\nNext, I will print today's date.\n…\nCompleted counting .py
  files (19 found)…"`) versus 128 for the final step alone, with the full answer *ending in* the old
  one. The full turn is what every path now returns. Rationale: `result.response` is agy's own
  contract for "what this turn produced", and this release's whole direction is to trust that
  contract rather than the bridge's reconstruction of it. The last-step rule was never a product
  decision — it was the best a transcript scrape could do — and it silently **drops content** whenever
  the model does the real work and then closes with a short "Done." The cost is narration noise on
  multi-step runs; the watch window exists to show that narration, but dropped content isn't
  recoverable.
- **Re-verified against agy 1.1.7 and 1.1.8 — nothing broke.** Before changing anything, the existing
  text path was confirmed live on 1.1.8: ask, conversation-pinned continue, and `--model` all returned
  clean. The new json path was then verified end-to-end through the bridge itself (answer, captured
  `conversation_id`, same-thread continue, `--model`, a tool-heavy run, and the non-watched
  `antigravity_image` path, which runs through `_run_agy` too). `VERIFIED_AGY_VERSION` → `(1, 1, 8)`
  so `antigravity_status` stops reporting "newer than verified". The watched paths were verified the
  same way — a live watched run, a live watched image generation, and the **pre-1.1.8 fallback**
  exercised by forcing the support probe off against a real agy (no `--output-format` in argv,
  transcript scrape, right answer).
- **The version gate is deliberate.** On 1.1.8 an unrecognised `--output-format` *value* is silently
  ignored and agy prints plain text (verified: `--output-format bogus` exited 0 with a normal answer),
  but a pre-1.1.8 agy has no such *flag* and could fail arg parsing on every call. So
  `supports_json_output()` checks the version and answers `False` when it can't be parsed, and
  `_parse_json_result` returns `None` for anything that isn't the expected object — a
  silently-ignored or removed flag degrades to the text path instead of crashing. An unexpected
  `status` that still carries a `response` returns the answer rather than discarding it.
- Structured output is **opt-in per caller**, not folded into `_agy_base_args`: the watch and image
  runners read agy's stdout as text while polling the transcript for live progress, and the swarm
  workers build their own argv, so only the plain ask/continue path requests it.
- Nothing else in 1.1.7 or 1.1.8 reaches the bridge. 1.1.7's `-p` fix (it sent a prompt before the
  account-eligibility check finished) is a benign win on the exact path the bridge drives; its
  disabled-plugins-still-running-hooks fix, MCP OAuth relaxation (agy as an MCP **client** — the
  opposite direction from this bridge), `/btw` first-action crash, and Windows CJK clipboard fix are
  interactive or client-side. Same for the rest of 1.1.8: `copyOnSelect` is a TUI setting, and the
  compound-command allow-always improvement is an interactive permission-prompt change that print mode
  bypasses anyway.

- **Watch mode now reads agy's event stream instead of scraping its transcript.** The watched runners
  (`antigravity_ask/continue` with `watch=true`, and watched image generation) request
  `--output-format stream-json` and consume agy's typed NDJSON events — `init` / `step_update` /
  `result` — live off stdout, via the new `_StreamWatch`. The premise was verified *before* the
  rewrite: events arrive **incrementally** (a 17 s run spread its 18 events over 12.4 s), and a live
  watched run through the bridge grew its step count 0 → 3 → 6 → 7 while agy worked. What the stream
  gives that the scrape could not: the real `tool_info.parameters.CommandLine` as a nested object
  (the transcript stores tool args JSON-encoded *inside a string* — that's what `_clean_tool_arg`
  unwraps), `text_delta` fragments per response step, explicit `ACTIVE`→`DONE` transitions, and a
  `conversation_id`. Consequence: a **watched** run now records its conversation for later pinning
  exactly like the plain path, closing an asymmetry where watch still leaned on
  `last_conversations.json`. This retires the timer-based transcript polling on agy 1.1.8+ — notable
  because agy has announced JSONL is going away in favour of SQLite, and watch was the last path that
  would have broken when it does.
- **`watch=true` and `watch=false` can no longer disagree about the answer.** Both now read the same
  `response` field from agy's result. Previously the watched path returned the transcript's last
  planner response while the plain path returned agy's `response`.

### Not adopted

- **`--json-schema`** — works (verified: it adds a validated `structured_output` object alongside the
  prose `response`), but no bridge tool currently needs a caller-supplied schema.

## [0.21.4] - 2026-07-24

### Changed

- **Re-verified against agy 1.1.6 — no code change needed.** agy self-updated 1.1.5 → 1.1.6, which
  added the `gemini-3.6-flash` family to `agy models` and moved the `settings.json` default to
  **Gemini 3.6 Flash (High)**. Verified live through the bridge: the default path and
  `--model gemini-3.6-flash-high` both round-tripped clean, and both read paths still work on 1.1.6's
  **unchanged** conversation schema — the JSONL transcript and the SQLite `steps` fallback each
  extracted the same answer from a real `-p` run. `validate_model` needed nothing: it matches whatever
  `agy models` prints, so the new slugs pass and typos still fail fast. `VERIFIED_AGY_VERSION` →
  `(1, 1, 6)` so `antigravity_status` stops reporting "newer than verified".
- **Docs refreshed for the new model list.** The module docstring, the `antigravity_ask` param docs,
  and the README's model table + FAQ now enumerate the 1.1.6 list (`gemini-3.6-flash-{low,medium,high}`
  ahead of the 3.5 flash, pro, Claude, and gpt-oss entries) and name `gemini-3.6-flash-high` as the
  default, so no documented example steers a caller at a stale default. `DOCUMENTED_AGY_MODELS` gains
  `gemini-3.6-flash-high` so the live-list guard test covers the new default.
- Nothing else in 1.1.6 reaches the bridge. Its one adjacent fix — print mode surfacing the real
  conversation-creation failure instead of a misleading "no active conversation" — only sharpens the
  error the bridge already reads on a failed run. The rest (Markdown custom agents, `/copy <n>` and
  streaming `/codesearch`, the temp-dir read grant, background-task double-spawn and print-mode
  fixes) is interactive-TUI or client-side work that doesn't touch the print-mode + transcript path
  this bridge drives.

## [0.21.3] - 2026-07-21

### Changed

- **agy 1.1.5 renamed every model — the docs, not the code, were what broke.** 1.1.5 introduced
  "stable, user-facing model slugs" accepted by `--model`, and `agy models` now reports *only* those:
  `gemini-3.5-flash-{low,medium,high}`, `gemini-3.1-pro-{low,high}`, `claude-sonnet-4-6`,
  `claude-opus-4-6-thinking`, `gpt-oss-120b-medium`. The old human labels (`"Gemini 3.5 Flash (High)"`,
  `"Claude Sonnet 4.6 (Thinking)"`) are gone from the list, so `validate_model` rejects them. Verified
  live on 1.1.5: the old label raised `unknown agy model ... expected one of: <slugs>` **without
  spending an agy call**, while `--model gemini-3.5-flash-high` round-tripped clean. No plumbing
  changed — validation matches whatever `agy models` prints — but every docstring and README example
  named a now-invalid label, i.e. the docs were steering callers into a guaranteed failed first call.
  All of them now name slugs, in `antigravity_ask` / `antigravity_continue` / `agent_swarm`, the
  module docstring, and the README's model table and FAQ.
- `VERIFIED_AGY_VERSION` → `(1, 1, 5)` so `antigravity_status` stops reporting "newer than verified".
  Nothing else in 1.1.5 reaches the bridge: the `/effort` command and `--effort` flag are a second
  model axis we deliberately don't pass (the slug already pins the effort variant), the agent-frontmatter
  `model` option and `subagent: false` fix are interactive-subagent features, the MCP fixes (embedded
  resources, auth crash, call timeouts) are agy acting as an MCP **client** — the opposite direction
  from this bridge — and the rest is TUI, `/diff`, `/btw`, and background-task lifecycle work. The
  headless-`settings.json` note that 1.1.5 repeats was already assessed in 0.21.2:
  `--dangerously-skip-permissions` still overrides those policies.

### Added

- **A test that would have caught this.** `test_documented_model_slugs_still_accepted_by_live_agy`
  checks every model name the docs hand to callers against the live `agy models` output, failing with
  the current list when agy renames things. The existing model tests all mock `list_agy_models`, and
  the plumbing is format-agnostic, so all 347 stayed green through a break that made every documented
  `model` value invalid — a green suite was not evidence the docs were right. Spends no AI Pro quota
  (`agy models` is a local subcommand) and skips where agy isn't installed.

## [0.21.2] - 2026-07-20

### Changed

- **Re-verified against agy 1.1.4 — no code change needed.** 1.1.4 walked back part of the 1.1.3
  headless gate: `-p` now honors your persisted `settings.json` policies (permissions, file access,
  sandbox mode, auto-execution, artifact review) rather than blanket-denying. The bridge's
  `--dangerously-skip-permissions` still overrides those policies, so it stays load-bearing and stays
  where it is. Verified live against a workspace deliberately **absent** from `trustedWorkspaces`,
  with a `permissions.allow` list naming neither file nor command access: a workspace file read
  returned the right contents, and a terminal command and a file write both executed.
  `VERIFIED_AGY_VERSION` is bumped to `(1, 1, 4)` so `antigravity_status` stops reporting
  "newer than verified", and the module docstring records the 1.1.4 review.
- Two 1.1.4 notes carried into the docs: the flag is now the only thing between a bridge call and
  the user's own `settings.json` policy (dropping it yields that policy, not 1.1.3's deny-all), and
  1.1.4's `/btw` fix — side-questions no longer leak into the conversation list as duplicates
  carrying the parent's title — removes one way for `_read_last_conv_id` to pin the wrong thread.

## [0.21.1] - 2026-07-16

### Fixed

- **agy 1.1.3 broke every tool-using Antigravity call; the bridge now passes
  `--dangerously-skip-permissions`.** 1.1.3 stopped headless `-p` from auto-approving tool calls:
  a tool needing a permission confirmation is **soft-denied** (print mode cannot prompt), agy exits
  **0** having done nothing, and the reason appears only on stderr. This denied even a plain file
  read, so `antigravity_ask` / `antigravity_continue` / `antigravity_image` and the antigravity
  `agent_swarm` workers could no longer read files or run commands. All six agy argv paths now go
  through a shared `_agy_base_args()` that passes the flag — agy's own remedy — restoring file
  writes, terminal commands and workspace reads (verified live end-to-end).
  - **The flag must precede `-p`.** agy's `-p`/`--print` takes the prompt as its *value*, so
    `-p --dangerously-skip-permissions <task>` parses the flag *as* the prompt and silently drops
    the task. `_agy_base_args()` documents this; every caller appends `-p` last.
  - **No opt-out knob**, deliberately. 1.1.3's gate is not a usable safety mode for this bridge (it
    soft-denies read-only reads and cannot prompt), so a "gated" call would be a sub-agent that can
    do nothing. The security posture is unchanged: `-p` still runs arbitrary code with your
    privileges — trusted prompts only.
- **A failed agy run no longer reports a misleading transcript error.** When agy exits 0 but writes
  neither stdout nor a readable transcript, every agy runner now folds agy's stderr into the raised
  error instead of surfacing only the scrape failure, which read as a bridge/schema bug and hid agy's
  actionable notice (e.g. the allow-rule 1.1.3 asks for). Covers all four paths: `_run_agy`, the
  watched `_run_agy_watched`, and both swarm text workers. (The image workers key off the produced
  file, not a transcript scrape, so their "no image produced" error was already meaningful.)

### Changed

- **Docs re-verified against agy 1.1.3** (badge, SECURITY notes, compat log, and the
  `VERIFIED_AGY_VERSION` constant → `(1, 1, 3)` so the startup staleness warning no longer fires on a
  current agy). Two long-standing claims are now retired: `--dangerously-skip-permissions` is no
  longer a no-op for `-p`, and an unknown `--model` no longer falls back silently — **1.1.2** made it
  hard-fail in print mode with a non-zero exit. `validate_model` stays: it fails fast without spending
  an agy call, and still matters on pre-1.1.2 agy.
- **All four backends re-verified against their current CLIs; only agy needed a code change.** The
  other three bumped without breaking anything the bridge depends on (flags and on-disk session
  layouts intact): **codex-cli 0.141.0 → 0.144.1** (live `codex_ask` round-trip) and **copilot 1.0.68
  → 1.0.69** (live set-then-resume round-trip — 1.0.69 adds a `--resume` convenience flag the bridge
  doesn't use, and `--session-id` still both sets and resumes an id) have their verified badges/notes
  bumped. **cursor-agent 2026.07.08 → 2026.07.09** is status-verified (found, logged in, flags/layout
  intact) but its live round-trip was deferred (Cursor usage limit), so its verified claim stays at
  2026.07.08.

## [0.21.0] - 2026-07-10

### Added

- **Fourth backend: Cursor (`cursor-agent`).** The bridge now drives Cursor's agent CLI alongside
  Antigravity, Codex, and Copilot, with the same shape as the others: `cursor_ask`,
  `cursor_continue`, and `cursor_status`, plus a `cursor` backend option in `agent_swarm`. Fifteen
  tools total.
  - **Stdout-native.** `cursor-agent -p --output-format text --trust` returns the clean final answer
    on stdout — no scraping, like Codex/Copilot.
  - **Deterministic, race-free continue.** The bridge mints a chat id with `cursor-agent create-chat`,
    runs the ask with `-p --resume <id>`, and pins it to the workspace; `cursor_continue` resumes that
    exact chat. Restart-proof fallback: the newest on-disk chat under
    `~/.cursor/chats/<md5(workspace)>/<chat-id>/` whose `meta.json` cwd matches.
  - **Wide model menu.** `model` maps to `--model` (GPT / Claude / Grok / Composer, and parameterized
    ids like `claude-opus-4-8[context=1m]`), validated against `cursor-agent models` and rejected on a
    typo — like agy.
  - **Sandbox knob** maps to cursor's mode/force flags for cross-backend uniformity: `read-only` =
    `--mode ask` (agent-enforced — write/shell tools unavailable; best-effort, not an OS sandbox, so
    for a hard boundary use Codex), `workspace-write` = `--force`, `danger-full-access` =
    `--force --sandbox disabled`.
  - **Watch mode** streams cursor's steps from its `--output-format stream-json` event stream (with a
    `cursor` swarm badge). Note: cursor stores its transcript in an opaque SQLite blob store, so a
    watched `cursor_continue` opens without prior-turn history (best-effort).
  - **Auth** uses your Cursor login (`cursor-agent login`) or a `CURSOR_API_KEY` env var; check with
    `cursor_status`. On Windows the `cursor-agent.CMD` shim is resolved via PATH; set `CURSOR_BIN` to
    override (mirrors `AGY_BIN` / `CODEX_BIN` / `COPILOT_BIN`).
  - Covered by a new `test_cursor.py` (54 offline tests) plus server/swarm wiring tests.

## [0.20.1] - 2026-07-10

### Fixed

- **The "newer bridge available" notice now shows on any single-backend install, not just
  Antigravity.** `codex_status` and `copilot_status` reported only their own CLI's version and auth,
  so a user who installed just Codex or just Copilot (each backend is independent) never saw the
  bridge's own update notice from a status tool — it lived only in `antigravity_status` and the
  startup stderr warning (which lands in host logs, not the chat). Both now prepend the same
  `bridge version` row (bridge version + best-effort GitHub update check, honoring
  `AGY_BRIDGE_NO_UPDATE_CHECK`) that `antigravity_status` already showed. Guarded by two regression
  tests.

## [0.20.0] - 2026-07-10

### Added

- **The bridge now teaches your MCP client how to use it.** The server ships a set of server-level
  `instructions` (FastMCP's `instructions=`, sent to the client in the `initialize` response), which
  a client like Claude Code injects into its model's context as an "MCP Server Instructions" block.
  So every user who installs the bridge gets their host model taught — with no README reading —
  *when* to reach for these tools (image generation → `antigravity_image`, independent sub-tasks →
  `agent_swarm`, a second/heavier model's opinion, or offloading grunt work off its own token
  budget), *which* backend to pick (Antigravity / Codex / Copilot and their sandbox differences),
  and the most common footgun (pass `workspace` = the project dir, or the sub-agent answers with no
  repo context). Kept deliberately tight — a routing guide, not a manual — since it costs context
  tokens every session; per-tool detail still lives in each tool's own description/annotations.
  Guarded by three regression tests (`test_server.py`).

## [0.19.5] - 2026-07-09

### Changed

- **Docs brought in line with the chat redesign.** The watch-mode README section still named the
  expand/collapse toggle by its old Turkish label ("daha fazla / daha az" → "show more / show less"),
  the GIF table header omitted Copilot ("agy or codex" → "agy, codex, or copilot"), and the GIF
  alt-text/caption described the old streaming view — reworded to the chat-conversation framing
  (a **CLAUDE** prompt bubble → collapsible step trace → Markdown answer card tagged by backend).
  Also refreshed `swarm_watch.py`'s module docstring, which still called the single-worker viewer a
  "singleton (`_WATCH_STATE`)" and mentioned a "typewriter" — neither true after the id-keyed
  multi-window state (`_WATCH_RUNS`) and the chat redesign.

## [0.19.4] - 2026-07-09

### Changed

- **Re-captured the watch GIFs with the English UI.** `assets/watch-ask.gif` and
  `assets/watch-image.gif` were regenerated after the 0.19.3 string fix, so the on-screen labels in
  the GIFs ("working…", "N steps", "show more", "close") now match the app instead of the earlier
  Turkish captures. Frames inspected again for privacy before commit — no paths/usernames leaked.

## [0.19.3] - 2026-07-09

### Changed

- **Watch window UI text is now all English.** A handful of labels in the chat viewers (single-worker
  and swarm per-worker) had slipped into Turkish during the redesign — they now read "working…",
  "show more" / "show less", "N steps", "jump to latest", "close", and "queued" (from "çalışıyor…",
  "daha fazla" / "daha az", "N adım", "en alta in", "kapat", "sırada").

## [0.19.2] - 2026-07-09

### Changed

- **Refreshed the watch-mode GIFs for the chat redesign.** `assets/watch-ask.gif` and
  `assets/watch-image.gif` now show the current chat UI (a **CLAUDE** prompt bubble → a live
  collapsible step trace → a Markdown answer card / inline image) instead of the prior terminal-style
  view. The capture tool (`tools/capture_watch_gif.py`) was made safe for a public asset: the `ask`
  capture uses a path-free prompt (a knowledge question + `git --version`) so agy touches no files
  and no absolute paths or usernames appear on screen, and the `image` capture saves under a neutral
  `C:\Users\Public` dir so the "Saved to …" caption carries no personal username. (The swarm
  dashboard GIF is unchanged — the chat redesign only touched the per-worker detail window, which
  that GIF doesn't capture.)

## [0.19.1] - 2026-07-09

### Changed

- **Codex/Copilot watch finishes ~2s sooner after the answer.** The streaming runners join their
  stdout/stderr reader threads after the process exits; when a lingering child holds the pipe open
  those joins hit their timeout, and two 2s joins made the window sit on "working" ~4s past the
  answer. Trimmed each grace to 1s (~2s total), keeping the "done" transition snappy. The answer is
  unaffected — it comes from codex's `-o` file / copilot's stream, not the trailing pipe.

### Tests

- **Regression guard for the 0.18.1 streaming-exit fix.** New unit tests in `test_codex.py` /
  `test_copilot.py` launch a fake CLI that emits its JSON events, spawns a child that keeps the
  stdout pipe open, then exits — asserting `run_codex_streaming` / `run_copilot_streaming` return
  promptly (on process exit) with the right answer instead of blocking on the lingering child. No
  codex/copilot quota (the fake is a local Python script).

## [0.19.0] - 2026-07-09

### Added

- **Concurrent single-worker watch runs no longer clobber each other's window.** The single-worker
  viewer's state was a process-wide singleton, so two watched runs that overlapped (e.g. a
  `codex_ask` and a `copilot_ask` at the same time — they don't share the agy lock) wrote into one
  shared window and garbled it. The viewer state is now keyed by a per-run id (`_WATCH_RUNS`): the
  common **sequential** case still reuses the `"main"` slot and its already-open window, but a run
  that begins while another is **still working** is given its own id and its **own window**. The
  browser page reads its id from the URL (`/?id=…`) and polls `/events?id=…`; `/image` validates the
  requested path against all live runs. Finished, unwatched runs are evicted so the map can't grow
  without bound. Verified: two concurrent runs render into two isolated windows (each shows only its
  own prompt/answer/backend); a unit test asserts the second run gets a distinct id and independent
  state.

## [0.18.1] - 2026-07-08

### Fixed

- **Codex/Copilot watch mode no longer hangs until timeout after the answer is ready.** The streaming
  runners (`run_codex_streaming` / `run_copilot_streaming`) ended their live loop on **stdout EOF**
  (`for line in proc.stdout`), but codex (and copilot — both node CLIs) can leave a child process
  holding the stdout pipe open after the turn completes, so the loop blocked past completion and the
  watched run only returned when the watchdog killed it at `timeout+30s` — the window showed the
  answer but kept spinning. Completion is now driven by **process exit** (`proc.wait(timeout=…)`) with
  stdout/stderr read on daemon threads, so the run finishes as soon as the CLI exits regardless of a
  lingering child (verified live: a codex watched ask returned in ~4.6s instead of timing out). This
  also drains stderr concurrently, closing the same pipe-buffer deadlock class fixed for agy in 0.17.2.
- **Fresh `workspace` dirs no longer crash the single-worker tools with `WinError 267`.** `antigravity_ask`
  / `antigravity_continue` / the image tool and `codex_*` / `copilot_*` set the child's cwd to
  `workspace` but didn't create it, so a not-yet-existing workspace failed with a cryptic "directory
  name is invalid". Each runner now `os.makedirs(workspace, exist_ok=True)` before spawning, matching
  what the swarm workers already did.

## [0.18.0] - 2026-07-08

### Added

- **Watch mode is now a chat conversation.** Both the single-worker viewer (`antigravity_ask` /
  `antigravity_continue` / the image tool / `codex_*` / `copilot_*` with `watch=true`) and the swarm's
  per-worker detail window were redesigned as a chat UI: the prompt shows as a **chat bubble** (long
  ones clamp with a **daha fazla / daha az** expand-collapse toggle), the agent's live steps stream in
  a collapsible "thinking" trace, and the answer arrives as a Markdown card tagged with the backend.
  Prompt bubbles are labelled **CLAUDE** (the MCP client authors the prompt), answers by backend
  (**AGY** / **CODEX** / **COPILOT**).
- **`*_continue` watch shows the conversation history.** A continued run now opens seeded with the
  **prior turns** of the conversation instead of a blank new window, so it reads as one ongoing
  thread. History is reconstructed from each backend's own session store — agy's JSONL transcript
  (user turns unwrapped from their `<USER_REQUEST>` envelope; the final planner response per turn),
  codex's rollout (`event_msg` `user_message` / `agent_message`), and copilot's `events.jsonl`
  (`user.message` / `assistant.message`). Best-effort: a fresh ask, an unresolved session, or an
  unreadable store yields no history and the run proceeds normally. (agy caps very long older turns in
  its transcript, so their tails can be clipped; the live/last turn is complete.)

## [0.17.2] - 2026-07-08

### Fixed

- **Watch mode no longer deadlocks on long answers (false timeouts + truncated output).** All four
  *watched* runners (`_run_agy_watched`, `_run_agy_image_watched`, and the swarm's
  `_run_text_worker_watched` / `_run_image_worker_watched`) opened agy with `stdout`/`stderr` as
  pipes but never drained them while polling — the classic `Popen` deadlock. Since agy 1.0.15+ writes
  its full final answer to stdout, a large answer filled the fixed OS pipe buffer, blocked agy's
  write, and hung it until the hard deadline fired: a **spurious timeout with a half-written
  transcript answer**. Each pipe is now drained on a background thread (a new `_drain_pipe` helper),
  matching what `subprocess.run` already does for the non-watched paths. Verified with a real 3 MB
  child: the old loop never exits (deadlock) while the drained loop finishes in 0.2 s with the full
  output captured. (The non-watched and Codex/Copilot streaming paths were never affected.)
- **Swarm detail window shows the whole prompt when expanded.** In the swarm watch dashboard's
  per-worker log window, a long prompt expanded past the bottom of the window with no scrollbar, so
  its tail was unreachable. The expanded prompt panel is now capped at `46vh` and scrolls internally,
  mirroring the single-worker viewer in `server.py`.

## [0.17.1] - 2026-07-08

### Changed

- **Verified against agy 1.1.0** (`VERIFIED_AGY_VERSION`), silencing the spurious "newer than
  verified" startup warning that fired for every 1.1.0 user. Full bridge round-trip re-confirmed live:
  `antigravity_ask` + conversation-pinned `antigravity_continue` return clean over stdout, and the
  state-file layout (`last_conversations.json`, JSONL-primary transcript, SQLite dual-write) is intact.
- **agy 1.1.0's new agent execution modes do not affect the bridge.** 1.1.0 added a `--mode` launch
  flag (`accept-edits` | `plan`) and a new interactive **request-review** default that pauses before
  file writes for a diff preview. Because the bridge spawns `-p` with **DEVNULL stdin**, the
  request-review approval gate never engages (it needs an interactive stdin) — print mode still
  auto-executes every tool call. Verified: a file-writing task completed in ~36 s (exit 0),
  identically with and without `--mode accept-edits`, so the bridge keeps passing neither `--mode`
  nor `--sandbox`.
- **Sandbox behavior unchanged on 1.1.0.** Re-verified that `--sandbox` still blocks terminal
  commands (a sandboxed terminal run timed out with no response, exit 1) but still does **not** gate
  `write_to_file` (a sandboxed write succeeded outside the workspace, exit 0). `--mode` and
  `--sandbox` coexist without error; neither makes `-p` safe. The SECURITY note stands.

## [0.17.0] - 2026-07-03

### Added

- **Model selection for Antigravity.** `antigravity_ask`, `antigravity_continue`, and the
  `antigravity` swarm backend now take an optional `model` — agy's `--model` (e.g.
  `"Gemini 3.1 Pro (High)"`, `"Claude Sonnet 4.6 (Thinking)"`). Through ~1.0.14 switching model in
  `-p` **hung** the call, so the bridge stayed single-model; **re-verified on agy 1.0.16 that the
  hang is fixed** — a Claude label answers as Anthropic Claude, a Gemini label as Gemini, each
  returning in seconds. Omit `model` to use agy's `settings.json` default (Gemini 3.5 Flash (High)).
  All three backends now expose the same `model` knob.
- **`agy models` validation.** agy **silently ignores** an unknown `--model` label (falls back to
  the `settings.json` default with no error), so a typo would quietly run the wrong model. The bridge
  now validates a requested label against `agy models` (`validate_model`) and rejects an unknown one
  up front — matching codex/copilot's fail-fast. If the label list can't be read (agy missing, models
  call failed), validation is skipped and the label passes through unchecked.

### Changed

- **Verified against agy 1.0.16** (`VERIFIED_AGY_VERSION`). State-file paths, transcript schema, and
  the 1.0.15 stdout path re-confirmed with a live round-trip; the `--model` print-mode fix is the
  notable change this release builds on.

## [0.16.0] - 2026-07-02

### Added

- **Third backend: the GitHub Copilot CLI (`copilot`).** Three new MCP tools —
  `copilot_ask`, `copilot_continue`, `copilot_status` — plus a `copilot` backend for `agent_swarm`
  (aliases `gh`/`github`) and full watch-mode support. Like Codex it's stdout-native: `copilot -p
  "…" -s` writes the clean answer straight to stdout (no scraping). Highlights, verified live against
  **copilot 1.0.68**:
  - **Deterministic, race-free continue.** `copilot`'s `--session-id <uuid>` both *sets* a new
    session's id and *resumes* an existing one, so the bridge generates the id itself, pins it to the
    workspace, and resumes that exact session — no rollout-scraping. Restart-proof fallback reads the
    newest `~/.copilot/session-state/<id>/workspace.yaml` whose `cwd` matches the workspace.
  - **Model selection** via `--model` (a first-class knob, like Codex's `-m`).
  - **`sandbox` knob** mapped to copilot's tool/path permissions for a uniform cross-backend field:
    `read-only` (default — best-effort: denies the local `write`/`shell` tools; **not** an OS
    sandbox, so unlike Codex it isn't a hard boundary), `workspace-write` (writes confined to the
    workspace), `danger-full-access` (`--allow-all`).
  - **Fast, predictable latency.** Runs headless with `--allow-all-tools --no-ask-user
    --no-auto-update`, and disables copilot's builtin GitHub-API MCP by default
    (`--disable-builtin-mcps`) because its flaky HTTP connect could stall a call up to ~60 s. Set
    `COPILOT_GITHUB_MCP=1` to keep it. `COPILOT_BIN` overrides the executable path (mirrors
    `AGY_BIN`/`CODEX_BIN`), useful since the winget install may be off a stale `PATH`.

### Changed

- **Verified against agy 1.0.15 — and now prefers agy's stdout.** agy 1.0.15 fixes the long-standing
  print-mode stdout bug on Windows: `agy -p` now writes its clean final answer straight to stdout in
  a non-TTY subprocess (verified empirically — stdout carries only the answer, no tool-calling
  narration). `_run_agy` now **prefers stdout when present** and falls back to the transcript/`.db`
  scrape only when it's empty (older agy, non-Windows per the changelog, or `--sandbox` runs). This
  removes the bridge's dependence on agy's *undocumented transcript schema* on the happy path — its
  single biggest fragility — and drops the flush-poll latency. Fully backward-compatible: the
  transcript path stays exercised everywhere stdout is empty. Bumped `VERIFIED_AGY_VERSION` to
  `(1, 0, 15)`. The other 1.0.15 changes don't touch this bridge (the "MCP connection timeout → 60 s"
  is agy acting as an MCP *client*, the opposite direction; the rest are interactive-TUI / paste /
  permissions-panel fixes).

## [0.15.3] - 2026-06-30

### Changed

- **Verified against agy 1.0.14.** Bumped `VERIFIED_AGY_VERSION` to `(1, 0, 14)`, silencing the
  startup compat warning and the status tool's "newer than verified" row. Confirmed with a live
  round-trip (`antigravity_status` green on every row; ask round-trip returns clean text): state-file
  paths, `last_conversations.json` (still keyed by workspace path), and the transcript schema (JSONL
  still primary, SQLite fallback intact) are unchanged across 1.0.13 **and** 1.0.14. Both releases are
  interactive-TUI / plugin / skill / browser-task work plus permission-rule tweaks — clipboard image
  paste in tmux, the lifted `/goal` max limit, subagent "always proceeds" artifact approval, the
  plugin-import directory-copy fix, TUI layout/viewport/rewind fixes, skill slash-prefix rendering,
  the prompt-editor undo/redo fix, the restored browser prompt sections, and the permission changes
  (strict-by-default "Always Approve" matching, a `regex:` opt-in, relaxed redirection checks) — none
  of which the headless `agy -p` path uses. Two items looked worth a closer check and both come up
  clean: 1.0.14's "MCP configuration path mismatch" fix is about agy loading custom MCP servers *as a
  client* (the opposite direction from this bridge, which drives agy via its CLI), and 1.0.13's
  removed "Resume in the same project" exit-hint line never mattered because the bridge reads the
  transcript, not agy's stdout (stdout is surfaced only on a non-zero exit). Permissions still do not
  gate `-p`, so the security posture is unchanged.

## [0.15.2] - 2026-06-25

### Changed

- **Verified against agy 1.0.12.** Bumped `VERIFIED_AGY_VERSION` to `(1, 0, 12)`, silencing the
  startup compat warning and the status tool's "newer than verified" row. Confirmed with a live
  round-trip (`antigravity_status` green on every row, ask round-trip returns clean text): state-file
  paths, `last_conversations.json` (still keyed by workspace path), and the transcript schema (JSONL
  still primary, SQLite fallback intact) are unchanged. 1.0.12 is interactive-TUI / rendering /
  keybinding / network-layer work — `--project`/`--new-project` flags and the "default project
  regardless of active workspace" resolution change, Esc-confirm in comment mode, OSC8 hyperlinks,
  reverse diff cycling, ctrl+o scrollback, Makefile/LaTeX code-block rendering, the AES-NI/DPI TLS
  fix, and backtab/pgdown key-string fixes — none of which the headless `agy -p` path uses. The new
  permission-config precedence (per-project files under `~/.gemini/config/projects/` now outrank
  `~/.gemini/antigravity-cli/settings.json`) is config the bridge never reads; the `model` field
  still lives in `settings.json`, and permissions still do not gate `-p`, so the security posture is
  unchanged. The bridge passes no `--project` flag — it relies on `cwd=workspace` plus conversation
  pinning, both verified intact.

## [0.15.1] - 2026-06-24

### Changed

- **Verified against agy 1.0.11.** Bumped `VERIFIED_AGY_VERSION` to `(1, 0, 11)`, silencing the
  startup compat warning and the status tool's "newer than verified" row. 1.0.11 is entirely
  interactive-TUI / keybindings / additive-env-var work (ctrl+c/ctrl+d handling, `/resume`, the
  ctrl+g AltScreen tool-confirmation view, keybinding validation and lazy `keybindings.json`
  creation, `USE_ADC` ADC auth, `AGY_CLI_CMD_OUTPUT_PERCENTAGE`, command-output/ANSI/VCS-tree
  rendering) — none of which the headless `agy -p` path uses. Its one auth change (return an empty
  config when unsigned in) touches agy's own config read; the bridge never reads agy's config, only
  state-file paths and the transcript. State-file layout, `last_conversations.json`, and the
  transcript schema (JSONL + SQLite fallback) are unchanged — re-confirmed via the status tool.

## [0.15.0] - 2026-06-23

### Added

- **SQLite (`.db`) transcript fallback.** When agy's JSONL transcript is missing or empty,
  `_read_response` now reads the answer from agy's SQLite conversation store
  (`conversations/<id>.db`) instead of failing — walking the `steps` table's protobuf `step_payload`
  (the planner response is the sub-message at field 20, its text at field 1) for the last completed
  planner step. This already covers `--sandbox` runs (which write no JSONL) and future-proofs the
  bridge against agy's announced switch to SQLite as the default conversation format. The reader was
  reverse-engineered and verified to match the JSONL answer across 115 local conversations (104
  byte-identical, 11 a superset, **0 wrong**).

## [0.14.1] - 2026-06-23

### Added

- **Unified `agent_swarm`** — one swarm tool that runs a heterogeneous list of tasks across **both**
  backends at once. Each task names its `backend` (`antigravity` or `codex`) plus a `prompt` (and,
  for Codex, `sandbox`/`model`); workers run concurrently in one pool and, with `watch=true`, share
  one **Agent Swarm** dashboard that now shows a per-worker backend badge.

### Changed

- **BREAKING** (despite the patch bump): removed `antigravity_swarm` and `codex_swarm` — use
  `agent_swarm` instead, passing `tasks=[{"backend": "antigravity"|"codex", "prompt": ...}, ...]`.
  `antigravity_image_swarm` is unchanged (Codex has no image model). Tool count 10 → 9.

### Fixed

- CI now also runs `test_codex.py` (it previously ran only `test_server.py` + `test_swarm.py`),
  which surfaced two latent POSIX bugs: a cwd test recursed infinitely (a monkeypatched `os.getcwd`
  called `os.path.abspath`, which re-enters `getcwd` when the path isn't absolute off-Windows), and
  `codex_bridge.format_swarm_results` used `os.path.basename` (wrong for backslash paths off-Windows).
  The recursion is fixed; the basename bug is moot — `swarm_codex` / `format_swarm_results` /
  `_broadcast_workspaces` became dead code when `agent_swarm` replaced the per-backend swarms, so they
  were removed.

## [0.14.0] - 2026-06-23

### Changed

- **BREAKING:** folded Codex's live watch view into a `watch=true` flag on `codex_ask` and
  `codex_continue` (and **removed the separate `codex_ask_watch` tool**), matching how the
  Antigravity tools have worked since v0.11.0. `codex_continue` gains watch mode (it had none
  before). Codex tool count drops 5 → 4; total 11 → 10. Update any client that called
  `codex_ask_watch` to pass `watch=true` to `codex_ask` instead.

## [0.13.0] - 2026-06-23

### Added

- **OpenAI Codex bridge** — drive `codex exec` as a sub-agent alongside Antigravity. Five new tools
  (in a new `codex_bridge.py` module): `codex_ask`, `codex_continue`, `codex_ask_watch`,
  `codex_swarm`, `codex_status`. Unlike `agy -p`, `codex exec` writes its final message to a file the
  bridge requests (`-o/--output-last-message`), so answers are read cleanly with **no
  transcript-scraping**; continue resumes the exact session via codex's own rollout files
  (`codex exec resume <id>`, with a cwd-matched on-disk fallback after a restart). Codex's
  `-s/--sandbox` is a **real** boundary (default `read-only`) and model selection (`-m`) works — both
  exposed as tool parameters. Verified on **codex-cli 0.141.0**.

### Changed

- **Renamed `antigravity-intern` → `agent-intern`** to reflect that the bridge now drives multiple
  agent CLIs (Antigravity + Codex), not just Antigravity. The MCP server name — and therefore the
  tool prefix — becomes `mcp__agent-intern__*`, so **update your client config**. The live viewer is
  now "Agent Intern" / "Agent Swarm". Backend-specific names are unchanged on purpose: the
  `antigravity_*` tools, the `AGY_BIN` / `AGY_BRIDGE_*` env vars, and "Antigravity" itself all keep
  their names.
- README documents both backends; the header animation now shows two Codex agents (cloud + `>_`)
  alongside two Antigravity agents.

## [0.12.1] - 2026-06-19

### Changed

- Re-verified state-file paths, `last_conversations.json`, and the `-p` JSONL transcript
  schema against **agy 1.0.10** (live `antigravity_status` + ask round-trip), and bumped
  `VERIFIED_AGY_VERSION` so the startup compat check no longer warns on 1.0.10. No functional
  change: nothing in agy 1.0.10 — bash-mode stdout escaping, PowerShell default shell, the new
  alert message type, the permission/`settings.json` fixes, or rundll32 browser sign-in — touches
  the paths, schema, or print-mode TTY-leak the bridge depends on.

## [0.12.0] - 2026-06-18

### Added

- Watch panels overhaul (aesthetics + animation + usability), terminal look kept:
  per-panel time progress bars (elapsed / timeout); the swarm dashboard also gains an
  overall done/total bar, per-row time bars, and keyboard navigation (↑/↓ select, ↵
  open); the worker detail window gains the Markdown + typewriter rendering and a copy
  button from the single-worker viewer; a "jump to latest" follow affordance; and
  status-glow / completion-pop animations.

### Changed

- Watch windows are now **reused** across repeated runs instead of stacking a new
  browser window each time watch mode is used — the bridge detects an already-open
  viewer (via its `/events` polling) and lets it pick up the new run (the page resets
  itself; the swarm dashboard rebuilds for the new fan-out). Set
  `AGY_WATCH_ALWAYS_NEW=1` to force a fresh window per run.

## [0.11.0] - 2026-06-18

### Changed

- **BREAKING:** folded the live "watch" view into the single-prompt tools as a
  `watch` flag instead of separate tools. `antigravity_ask`, `antigravity_continue`
  and `antigravity_image` now take **`watch=true`** to open the Antigravity Intern
  browser window — matching `antigravity_swarm`'s existing `watch` flag. This also
  means **`antigravity_continue` gains watch mode** (it had none before). Tool count
  drops from eight to six.
- Swarm dashboard now shows the **full prompt**: dashboard rows wrap to 3 lines
  (were single-line, ellipsis-clipped), and each worker's detail window shows the
  complete, untruncated prompt in an **expandable** PROMPT pane (click to expand /
  collapse). The truncated row caption is unchanged.

### Removed

- **BREAKING:** `antigravity_ask_watch` and `antigravity_image_watch` — superseded
  by `watch=true` on `antigravity_ask` / `antigravity_image`.

## [0.10.4] - 2026-06-18

### Changed

- Docs: refreshed the `bridge version` example in the README so the illustrative
  versions don't imply a stale release is current.

## [0.10.3] - 2026-06-18

### Changed

- Docs: document the in-chat update notice in the README — both surfaces (the
  `bridge version` row in `antigravity_status`, visible in the client's chat,
  and the startup stderr warning in host logs). Refreshes the PyPI
  long-description.

## [0.10.2] - 2026-06-18

### Added

- `antigravity_status` now reports the bridge's own version and whether a newer
  release is available (e.g. `v0.10.1 -> v0.10.2 available; upgrade: uvx
  antigravity-intern@latest`). This surfaces the update notice **in the MCP
  client's chat** — the startup stderr warning only reaches the host's logs.
  Best-effort GitHub check; honors `AGY_BRIDGE_NO_UPDATE_CHECK` and never flips
  the overall status to PROBLEMS FOUND (an available update is informational).

## [0.10.1] - 2026-06-18

### Changed

- Docs: reworked install guidance now that the package is live on PyPI.
  `uvx antigravity-intern` is the recommended install, with **opt-in** updates —
  uvx caches and does not auto-upgrade, so the bridge only runs a release you
  chose to install (it runs unsandboxed code, so this is deliberate). Upgrade
  with `uvx antigravity-intern@latest`; `@latest` in the config opts into
  hands-off auto-updates. Corrected an earlier inaccurate "latest on every
  launch" claim, and swapped the GitHub-release badge for a PyPI version badge.

## [0.10.0] - 2026-06-17

### Added

- **PyPI packaging + `uvx` install.** `antigravity-intern` is now an installable
  package with an `antigravity-intern` console entry point, so it can be launched
  with `uvx antigravity-intern` (isolated) instead of a hardcoded path to
  `server.py`.
- **MCP tool annotations.** All eight tools now carry MCP annotations
  (`readOnlyHint` / `idempotentHint` / `openWorldHint` / `title`) so clients can
  reason about which tools are safe — `antigravity_status` is read-only and
  idempotent; the agy-invoking tools are flagged open-world and non-read-only.
- **Native MCP progress notifications.** `antigravity_ask`, `antigravity_continue`
  and `antigravity_image` now emit MCP progress (a coarse elapsed/timeout bar)
  while agy works, for clients that send a progress token. The browser "watch"
  tools are unchanged.
- **CI** (`.github/workflows/ci.yml`): ruff + offline tests on Windows / macOS /
  Linux across Python 3.10–3.13.
- **Release automation**: tagging `vX.Y.Z` cuts a GitHub Release with generated
  notes (`release.yml`) and publishes to PyPI via Trusted Publishing
  (`publish.yml`).

## [0.9.0] - 2026-06-17

### Added

- **Startup update check.** The server polls the GitHub tags API once at launch
  and logs a one-line warning if a newer release is tagged than the running
  `__version__`. Best-effort: silent when offline/rate-limited, never blocks
  startup. Opt out with `AGY_BRIDGE_NO_UPDATE_CHECK=1`; point at a fork with
  `AGY_BRIDGE_REPO`.

## [0.8.0] - 2026-06-17

### Added

- `antigravity_swarm` and `antigravity_image_swarm`: run several agy workers in
  parallel, each in an isolated state dir, with error isolation.
- Live browser "watch" mode (`antigravity_ask_watch`, `antigravity_image_watch`)
  that streams agy's steps and shows generated images inline.

### Changed

- **BREAKING:** rebranded to "Antigravity Intern"; tools renamed `agy_*` →
  `antigravity_*`.

### Removed

- **BREAKING:** `antigravity_ask_stream` (superseded by watch mode).

[Unreleased]: https://github.com/SinanTufekci/agent-intern/compare/v0.44.0...HEAD
[0.44.0]: https://github.com/SinanTufekci/agent-intern/compare/v0.43.0...v0.44.0
[0.43.0]: https://github.com/SinanTufekci/agent-intern/compare/v0.42.0...v0.43.0
[0.42.0]: https://github.com/SinanTufekci/agent-intern/compare/v0.41.2...v0.42.0
[0.41.2]: https://github.com/SinanTufekci/agent-intern/compare/v0.41.1...v0.41.2
[0.41.1]: https://github.com/SinanTufekci/agent-intern/compare/v0.41.0...v0.41.1
[0.41.0]: https://github.com/SinanTufekci/agent-intern/compare/v0.40.1...v0.41.0
[0.40.1]: https://github.com/SinanTufekci/agent-intern/compare/v0.40.0...v0.40.1
[0.40.0]: https://github.com/SinanTufekci/agent-intern/compare/v0.39.0...v0.40.0
[0.39.0]: https://github.com/SinanTufekci/agent-intern/compare/v0.38.0...v0.39.0
[0.38.0]: https://github.com/SinanTufekci/agent-intern/compare/v0.37.1...v0.38.0
[0.37.1]: https://github.com/SinanTufekci/agent-intern/compare/v0.37.0...v0.37.1
[0.37.0]: https://github.com/SinanTufekci/agent-intern/compare/v0.36.0...v0.37.0
[0.36.0]: https://github.com/SinanTufekci/agent-intern/compare/v0.35.0...v0.36.0
[0.35.0]: https://github.com/SinanTufekci/agent-intern/compare/v0.34.0...v0.35.0
[0.34.0]: https://github.com/SinanTufekci/agent-intern/compare/v0.33.0...v0.34.0
[0.33.0]: https://github.com/SinanTufekci/agent-intern/compare/v0.32.1...v0.33.0
[0.32.1]: https://github.com/SinanTufekci/agent-intern/compare/v0.32.0...v0.32.1
[0.32.0]: https://github.com/SinanTufekci/agent-intern/compare/v0.31.1...v0.32.0
[0.31.1]: https://github.com/SinanTufekci/agent-intern/compare/v0.31.0...v0.31.1
[0.31.0]: https://github.com/SinanTufekci/agent-intern/compare/v0.30.3...v0.31.0
[0.30.3]: https://github.com/SinanTufekci/agent-intern/compare/v0.30.2...v0.30.3
[0.30.2]: https://github.com/SinanTufekci/agent-intern/compare/v0.30.1...v0.30.2
[0.30.1]: https://github.com/SinanTufekci/agent-intern/compare/v0.30.0...v0.30.1
[0.30.0]: https://github.com/SinanTufekci/agent-intern/compare/v0.29.1...v0.30.0
[0.29.1]: https://github.com/SinanTufekci/agent-intern/compare/v0.29.0...v0.29.1
[0.29.0]: https://github.com/SinanTufekci/agent-intern/compare/v0.28.1...v0.29.0
[0.28.1]: https://github.com/SinanTufekci/agent-intern/compare/v0.28.0...v0.28.1
[0.28.0]: https://github.com/SinanTufekci/agent-intern/compare/v0.27.0...v0.28.0
[0.27.0]: https://github.com/SinanTufekci/agent-intern/compare/v0.26.0...v0.27.0
[0.26.0]: https://github.com/SinanTufekci/agent-intern/compare/v0.25.1...v0.26.0
[0.25.1]: https://github.com/SinanTufekci/agent-intern/compare/v0.25.0...v0.25.1
[0.25.0]: https://github.com/SinanTufekci/agent-intern/compare/v0.24.0...v0.25.0
[0.24.0]: https://github.com/SinanTufekci/agent-intern/compare/v0.23.1...v0.24.0
[0.23.1]: https://github.com/SinanTufekci/agent-intern/compare/v0.23.0...v0.23.1
[0.23.0]: https://github.com/SinanTufekci/agent-intern/compare/v0.22.1...v0.23.0
[0.22.1]: https://github.com/SinanTufekci/agent-intern/compare/v0.22.0...v0.22.1
[0.22.0]: https://github.com/SinanTufekci/agent-intern/compare/v0.21.4...v0.22.0
[0.21.4]: https://github.com/SinanTufekci/agent-intern/compare/v0.21.3...v0.21.4
[0.21.3]: https://github.com/SinanTufekci/agent-intern/compare/v0.21.2...v0.21.3
[0.21.2]: https://github.com/SinanTufekci/agent-intern/compare/v0.21.1...v0.21.2
[0.21.1]: https://github.com/SinanTufekci/agent-intern/compare/v0.21.0...v0.21.1
[0.21.0]: https://github.com/SinanTufekci/agent-intern/compare/v0.20.1...v0.21.0
[0.20.1]: https://github.com/SinanTufekci/agent-intern/compare/v0.20.0...v0.20.1
[0.20.0]: https://github.com/SinanTufekci/agent-intern/compare/v0.19.5...v0.20.0
[0.19.5]: https://github.com/SinanTufekci/agent-intern/compare/v0.19.4...v0.19.5
[0.19.4]: https://github.com/SinanTufekci/agent-intern/compare/v0.19.3...v0.19.4
[0.19.3]: https://github.com/SinanTufekci/agent-intern/compare/v0.19.2...v0.19.3
[0.19.2]: https://github.com/SinanTufekci/agent-intern/compare/v0.19.1...v0.19.2
[0.19.1]: https://github.com/SinanTufekci/agent-intern/compare/v0.19.0...v0.19.1
[0.19.0]: https://github.com/SinanTufekci/agent-intern/compare/v0.18.1...v0.19.0
[0.18.1]: https://github.com/SinanTufekci/agent-intern/compare/v0.18.0...v0.18.1
[0.18.0]: https://github.com/SinanTufekci/agent-intern/compare/v0.17.2...v0.18.0
[0.17.2]: https://github.com/SinanTufekci/agent-intern/compare/v0.17.1...v0.17.2
[0.17.1]: https://github.com/SinanTufekci/agent-intern/compare/v0.17.0...v0.17.1
[0.17.0]: https://github.com/SinanTufekci/agent-intern/compare/v0.16.0...v0.17.0
[0.16.0]: https://github.com/SinanTufekci/agent-intern/compare/v0.15.3...v0.16.0
[0.15.3]: https://github.com/SinanTufekci/agent-intern/compare/v0.15.2...v0.15.3
[0.15.2]: https://github.com/SinanTufekci/agent-intern/compare/v0.15.1...v0.15.2
[0.15.1]: https://github.com/SinanTufekci/agent-intern/compare/v0.15.0...v0.15.1
[0.15.0]: https://github.com/SinanTufekci/agent-intern/compare/v0.14.1...v0.15.0
[0.14.1]: https://github.com/SinanTufekci/agent-intern/compare/v0.14.0...v0.14.1
[0.14.0]: https://github.com/SinanTufekci/agent-intern/compare/v0.13.0...v0.14.0
[0.13.0]: https://github.com/SinanTufekci/agent-intern/compare/v0.12.1...v0.13.0
[0.12.1]: https://github.com/SinanTufekci/agent-intern/compare/v0.12.0...v0.12.1
[0.12.0]: https://github.com/SinanTufekci/agent-intern/compare/v0.11.0...v0.12.0
[0.11.0]: https://github.com/SinanTufekci/agent-intern/compare/v0.10.4...v0.11.0
[0.10.4]: https://github.com/SinanTufekci/agent-intern/compare/v0.10.3...v0.10.4
[0.10.3]: https://github.com/SinanTufekci/agent-intern/compare/v0.10.2...v0.10.3
[0.10.2]: https://github.com/SinanTufekci/agent-intern/compare/v0.10.1...v0.10.2
[0.10.1]: https://github.com/SinanTufekci/agent-intern/compare/v0.10.0...v0.10.1
[0.10.0]: https://github.com/SinanTufekci/agent-intern/compare/v0.9.0...v0.10.0
[0.9.0]: https://github.com/SinanTufekci/agent-intern/compare/v0.8.0...v0.9.0
[0.8.0]: https://github.com/SinanTufekci/agent-intern/releases/tag/v0.8.0
