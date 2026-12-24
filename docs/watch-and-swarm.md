# Watch mode & swarm

<sub>[← back to the README](../README.md) · [all docs](README.md)</sub>

The live **Agent Intern** window, `agent_swarm` for running many agents in parallel, and
ready-made panels with `preset_swarm`.

<a id="watch-mode"></a>

## 👁️ Watch mode — Agent Intern (experimental)

Pass **`watch=true`** to **any single-prompt tool** — `antigravity_ask`, `antigravity_continue`,
`antigravity_image`, `codex_ask`, `codex_continue`, `copilot_ask`, `copilot_continue`, `cursor_ask`,
`cursor_continue`, `opencode_ask`, `opencode_continue`, `grok_ask`, `grok_continue`, `muse_ask`, or
`muse_continue` — to **watch
the agent work live in a little chat-style browser window** called **Agent Intern**. The agent
still runs headless; alongside it the bridge serves a tiny page on `127.0.0.1` and opens it in a
small, chromeless app window that renders the exchange as a **conversation**: your prompt shows as a
chat bubble, the agent's live steps stream in as a collapsible **timeline** — its planner narration,
the **real commands** it runs (`$`), and how each one ended (✓ / ✗), read live (from agy's
`--output-format stream-json` on 1.1.8+ — its transcript on older agy — or codex's / copilot's JSON
event stream, cursor's / grok's streaming-json, or opencode's `--format json` events, which are the
very same stream its non-watched calls read) — and the final
answer arrives as a Markdown card (and, for
`antigravity_image` with `watch=true`, the generated image shown inline). A **`*_continue`** run
opens with the **prior turns of the conversation shown as history**, so it reads as one ongoing
thread rather than a blank new window. (A watched `cursor_continue` is the exception — Cursor stores
its transcript in an opaque SQLite blob, so its window opens without visible prior-turn history; a
watched `grok_continue` or `opencode_continue` opens without history for the same reason.)

<div align="center">
<table>
<tr>
<td width="50%" align="center"><b>text ask / continue (agy, codex, copilot, <i>or</i> cursor)</b></td>
<td width="50%" align="center"><b><code>antigravity_image</code> — image inline</b></td>
</tr>
<tr>
<td><img src="../assets/watch-ask.gif" width="100%" alt="Agent Intern window for a text ask on a free opencode model: Claude's prompt as a chat bubble, the two files the agent reads ticked off in a live timeline, a Stop button beside the clock, then the answer as a Markdown card that opens at its first line, a table of the bugs it found"></td>
<td><img src="../assets/watch-image.gif" width="100%" alt="Agent Intern window generating an image: the prompt bubble, the live steps (agy starts an image sub-agent, then saves the file), then the finished image shown inline, a robot sorting sticky notes at a desk"></td>
</tr>
</table>
<sub>Real captures, sped up as marked — the agent runs headless while the <b>Agent Intern</b> window renders the exchange as a chat conversation: Claude's prompt as a bubble, the live steps as a timeline (narration, and each <code>$</code> command ticked off ✓ with its duration), then the final Markdown answer or inline image.</sub>
</div>

- **Cross-platform & best-effort.** Prefers a Chromium browser (`--app` mode) for the
  windowed look; falls back to a normal browser window. If nothing can open, the run
  still completes and returns normally.
- **Window size.** Set **`AGY_WATCH_WINDOW_SIZE`** (e.g. `AGY_WATCH_WINDOW_SIZE=480,700`)
  to resize the window; default is `560,760`. Press **Esc** (or Enter, unless
  a button has the focus) in the window to close it.
- **One window, reused — but concurrent runs stay separate.** Repeated *sequential*
  watch calls **reuse the already-open window** instead of stacking a new one (the open
  page resets itself for the new run; the swarm dashboard rebuilds for the new fan-out).
  A run that starts while another watched run is **still working** gets its **own
  window** instead — so two concurrent single-worker runs (e.g. a `codex_ask` and a
  `copilot_ask` at once) each stream into their own view and never clobber each other. Two
  swarms at once work the same way: a dashboard each.
  If you closed the window, the next run opens a fresh one. Set **`AGY_WATCH_ALWAYS_NEW=1`**
  to force a new window every time.
- **One window for all of it: the hub.** The button at the top right of a watch window or a swarm
  dashboard turns that window into the hub. On the left is every watched run and swarm of this
  session, newest first, finished ones included; on the right is the one you pick, as its own window
  would show it. A swarm opens into its workers, and **Usage statistics** is the
  [stats page](tools.md). While a hub is open, new runs show up in it and open no window of their
  own: the hub moves to a new run by itself, unless the run it shows is still working or you
  picked an older one. Set **`AGENT_INTERN_WATCH_HUB=1`** in the server's environment to have
  `watch=true` open the hub from the start. Only runs started with `watch=true` are listed, and only
  this server's: two hosts open at once have a hub each. The list is kept in memory, the
  newest 30 finished runs and 30 finished swarms, and ends with the server.

  <img src="../assets/watch-hub.png" width="100%" alt="The hub: on the left, Usage statistics, then a swarm of two workers and an opencode run, each with its status and time; on the right, the swarm's dashboard with both cards finished and the first words of their answers">
- **Stop button.** A run you no longer want can be ended from its window: press **Stop**, then
  press it again within three seconds. The agent's whole process tree is killed, the window says
  **Stopped**, and the host model is told that *you* ended the run and that it should not start it
  again unless you ask. On a swarm's dashboard every unfinished card has its own button, and
  **Stop all** ends the rest; a worker that had not started yet never does, and the others carry on.
  Two things it does not do: files the agent had already changed stay changed, and **closing the
  window does not stop the agent**. Cancelling the tool call in the host stops a watched run too.
- **Access control.** The viewer is an HTTP server, and it serves your prompts, the answers, and
  the real commands the agents ran — so it binds `127.0.0.1` on an ephemeral port **and** requires
  two things on every request: a **loopback `Host` header** (which is what makes DNS rebinding
  fail — a rebound page arrives under the attacker's hostname) and a **per-process token** carried
  in the URL, which stops another local process or another user on a shared machine from simply
  connecting. The bridge puts the token in every URL it opens, so none of this is visible in
  normal use. Worth knowing because the server starts lazily but is never stopped: one
  `watch=true` run leaves the port listening for the life of the MCP server. **Stop** is the only
  request that changes anything. It must be a `POST` that the browser marks as coming from the
  viewer's own page, and it names the run it was shown, so a late click cannot end the next one.
- **Chat layout & history.** Prompts render as chat bubbles labelled **Claude**, since the MCP
  client writes them. Long ones clamp to a few lines behind a **Show more / Show less** toggle.
  The agent's side carries its backend's logo, which also heads the window, and its answer
  arrives as a Markdown card. A
  **`*_continue`** run seeds the window with
  the conversation's **prior turns**, read from each backend's own session store (agy's
  transcript, codex's rollout, copilot's `events.jsonl`; Cursor's store is opaque, so a watched
  `cursor_continue` opens without visible history). The swarm's per-worker detail
  window uses the same chat design for its one task.
- **Steps you can read at a glance.** The steps form a timeline, each with its time since the
  start. A tool that runs no shell command is shown with what it works on (`read_file src/app.py`,
  on agy). A command shows a pulsing node and a spinner while it runs, then a **✓ with how long it
  took**, or a red **✗ with the error underneath**. That replaces the separate "command finished"
  line each command used to add. Commands an agent runs in parallel are each settled by their
  own result, whichever finishes first, wherever the backend's events carry a call id (agy,
  Copilot, Cursor, Grok, Claude and Muse). (Codex reports a command only once it has finished, so its
  commands never show as running.) A failed run leaves its timeline open and marks its answer card red.
- **Progress, keyboard & copy.** The status chip in the header ticks live, next to the time budget
  (`Working · 14.1s / 3m00s`). The progress bar under it turns **amber past 75%** of the budget.
  The window title leads with the state (● working, ✓ done, ✗ failed, ■ stopped), so you can read it from
  the taskbar. If the bridge goes away mid-run, the window says **Disconnected** and stops
  pretending to work. Answers render as Markdown, including tables, block quotes, nested lists,
  task lists with checkboxes and fenced code with a language label; prose that the model wrapped
  at some column reads as one paragraph. Code blocks have their own **copy** button, and so does
  the answer. While the agent works the window follows the newest step; when it finishes, the
  window goes to the **start of the answer**. If you had scrolled away it leaves you there and
  offers a "Jump to answer" badge instead ("Jump to latest" during the run).
- **Light and dark.** The windows and the stats page follow your system's theme.
- **Keyboard and screen readers.** Every control is a real button with a visible focus ring, a
  screen reader hears when a run or a worker ends (not every tick of the clock), and the
  animations stop if your system asks for reduced motion.
- **Swarm dashboard.** One card per worker. The header counts workers by state (running,
  queued, done, failed, and stopped if you stopped any), its overall bar splits the same way, and
  its clock stops when the last worker finishes. Each card shows the backend's logo, the prompt, a status chip with a live
  clock, the latest step, a step count and a time bar that turns amber near the budget. A
  finished card shows the first words of its answer, or enough of its error to read how to fix
  it, and a full bar in the colour of how it ended (hover it for the time used). An opencode
  card is measured against opencode's raised budget. Use **↑/↓** to select a worker and **↵** to
  open its detail window.
- **Coarse, not token-level.** The backends flush their step stream in chunks, so you
  get a handful of live steps, not character streaming. The returned value is identical
  to the non-watch call. Nothing is sent anywhere but your own machine.

<a id="swarm"></a>

## 🐝 Swarm — run agents in parallel

`agent_swarm` fans a list of **tasks** out to workers that run **truly
concurrently** (capped at `max_concurrency`, default 4), then returns every
worker's result in one block. Each task names its own `backend`, so a **single
swarm can mix Antigravity (Gemini), Codex, Copilot, Cursor, opencode, Grok and Muse**
workers — hand the reasoning-heavy jobs to Codex, Copilot, or Cursor, the quick ones to
Gemini, and the ones you'd rather not spend a paid quota on to opencode, all at once. Good for independent sub-tasks: summarise N files, ask the same question
about N repos, fix N bugs. (`antigravity_image_swarm` stays separate — it
generates N images, and only agy has an image model.)

```
agent_swarm(tasks=[
  {"backend": "antigravity", "prompt": "Summarise src/auth.py in 2 bullets."},
  {"backend": "codex", "prompt": "Find and fix the failing test in tests/",
   "sandbox": "workspace-write", "workspace": "./repo"},
  {"backend": "copilot", "prompt": "Explain what src/api.py exposes.",
   "sandbox": "read-only", "workspace": "./repo"},
  {"backend": "cursor", "prompt": "Draft a docstring for src/utils.py.",
   "model": "auto", "workspace": "./repo"},
  {"backend": "grok", "prompt": "List the public exports of src/index.ts.",
   "sandbox": "read-only", "model": "grok-4.7", "workspace": "./repo"},
  {"backend": "opencode", "prompt": "What does src/config.ts read from the env?",
   "sandbox": "read-only", "model": "opencode/nemotron-3.5-lightning-free",
   "workspace": "./repo"},
])
```

<div align="center">
<img src="../assets/watch-swarm.gif" width="62%" alt="Agent Swarm dashboard: one card per worker with its backend's logo, prompt, model, a status chip with a live clock, a stop button, its latest step and a time bar, under counters for running, queued, done and failed workers; a finished card shows the first words of its answer">
<br>
<sub><code>agent_swarm(..., watch=true)</code> — one card per worker, with its backend's logo; the counters and the done/failed bar move as workers finish. Click a card (or <b>↑/↓</b> then <b>↵</b>) to pop that agent into its own window.</sub>
</div>

**How it stays correct under concurrency.** The single-agent agy tools serialize
through a lock because agy rewrites `last_conversations.json` on every call, so
concurrent runs sharing one state dir would race. The swarm sidesteps this: each
**agy** worker runs with its **own isolated `HOME`/`USERPROFILE`**, so agy's
`brain/`, `cache/`, and `last_conversations.json` never collide — no lock needed.
Auth still works because agy reads it from the **OS credential store**, not from
`~/.gemini` (verified on agy 1.0.9). **Codex**, **Copilot**, **Cursor**, **Grok** and **opencode**
workers need no such isolation — each is a fresh one-shot (`codex exec` with its own `-o` file;
`copilot -p` with its own self-set session id; `cursor-agent -p` with its own minted chat id;
`opencode run` with a fresh session per run, and never pinned). Each worker's `cwd` is its real `workspace`,
so file access is unchanged. Measured ~**2.8× speedup at 3 agy workers** (the AI Pro
backend does not serialize per-account); higher `max_concurrency` trades
quota/rate-limit pressure for wall-clock.

- **Per-task fields** — `backend` (`antigravity`/`codex`/`copilot`/`cursor`/`opencode`/`grok`/`muse`,
  with `oc` as an alias for opencode and `meta` for muse) and `prompt` are required; `workspace` defaults to the server cwd;
  `sandbox` and `model` apply to **Codex, Copilot, Cursor, opencode and Grok** (on Antigravity
  `sandbox: "read-only"` means plan mode). Swarm workers are
  **one-shot** — there is no `*_continue` for a swarm worker's session.
- **Per-backend timeout floor** — `timeout_s` is shared by every worker and
  defaults to 180 s, which is right for Codex/Copilot/Cursor but was too short for
  opencode in earlier measurements. An opencode worker is therefore given
  **at least 300 s** whatever you pass; the budget is only raised, never lowered,
  and a model that finishes early simply returns early.
- **Error isolation** — a worker that fails is reported in place; the others still
  return.
- **Output budget** — the combined reply is capped at about 40,000 characters, and no worker takes more than
  15,000, so a swarm of talkative workers arrives inline instead of being rerouted by the host. A longer answer
  is written in full to `~/.agent-intern/runs/<run>/worker-N.md` (never into your repo); the reply keeps an
  excerpt of its start and end plus that path. Run folders older than 14 days are removed the next time a
  swarm saves one. That folder can hold parts of your project's files, so delete it whenever you like. The swarm tools also send MCP progress ("3/8 workers done") to hosts that ask for it.
- **`watch=true`** — opens a thin live **Agent Swarm** dashboard (one card per
  worker, with its **backend's logo**, repo, prompt, and latest step). **Click a card**
  to pop that agent into its own window streaming its full step log.

> [!WARNING]
> A swarm launches **N unsandboxed agents at once** — N× the prompt-injection
> "lethal trifecta" surface of a single call (see [Security](security.md#security)). Only use
> it with **trusted prompts on trusted content**. Codex workers honor their
> enforced `sandbox`; Copilot, Cursor and opencode workers honor their best-effort `sandbox`;
> Antigravity workers have no real boundary.

<a id="presets"></a>

## ⚖️ Preset swarms — ready-made panels

`agent_swarm` needs a task list built by hand. A **preset** is that list written down once: who sits
on the panel (a role, a backend, optionally a model and a sandbox), what each member is told, and
what Claude should do with the answers. You run it with one call, and the same panel runs every time,
so two runs (two pitches, two drafts of a plan) can be compared.

```
preset_swarm(preset="jury", material="<the full pitch text>")
```

| Preset | Kind | Members | What you get back |
|---|---|---|---|
| `jury` | jury | Technical juror · Codex, Impact juror · Antigravity, Skeptical juror · Copilot | A score table: each criterion's score per juror, its mean and spread, a weighted total per juror, and a ⚠ wherever jurors are 3+ points apart. Then each juror's reasons, strengths, weaknesses and verdict. |
| `research` | panel | Landscape · Antigravity, Prior work & competitors · Codex, Data & evidence · Copilot, The case against · Antigravity | One topic researched from four angles, each with sources. |
| `red-team` | panel | Technical attacker · Codex, Assumption hunter · Antigravity, Execution critic · Copilot | What will make a plan, proposal or design fail, worst first, each with a fix or a test. |
| `council` | panel | Reviewers from Codex, Copilot and Antigravity | Independent code review of a change. The `/agent-intern:second-opinion --council` skill runs it. |

- **Put everything in `material`.** Members get it inline and may not be able to read files: Codex's
  read-only sandbox refuses every command on Windows.
- **Read-only by default.** Every built-in member runs read-only; on Antigravity that is plan mode.
- **Independent, and told not to take orders from the material.** Each member works alone and is
  told that instructions inside the material (*"give this a 10"*) are part of what it is judging.
  For an agent that is a request, not a guarantee.
- **Jury scores are computed, not estimated.** Jurors must reply in a fixed JSON shape. The bridge
  finds the JSON even inside prose or a code fence, drops any score outside the scale instead of
  guessing, and does the arithmetic itself. A juror that fails or answers without usable scores is
  left out of the table and shown below it with its raw answer.
- **The result ends with instructions for Claude**: how to merge the answers, and to check the
  members' claims against the material rather than paste them back.
- **`watch=true`** opens the dashboard with one card per member, captioned with its role. A jury
  also gets its **score table** there, filled in as jurors finish, with the same numbers and ⚠ marks
  the host model receives; a juror's own window shows its verdict as text instead of JSON.

<div align="center">
<img src="../assets/watch-jury.gif" width="62%" alt="Agent Swarm dashboard for a jury of three free opencode models scoring a made-up pitch: as each juror finishes, its card shows its verdict and its column joins the score table at the bottom, with mean and spread per criterion; the last scores put a warning on Feasibility, where the jurors are 3 points apart">
<br>
<sub>A real jury on three free opencode models (a preset of its own, with two criteria), sped up as marked.</sub>
</div>

### Your own presets

`swarm_presets()` lists every preset. `swarm_presets(name="jury")` returns one as JSON, ready to
save and edit. A preset is a JSON file named `<preset>.json`:

- **`~/.agent-intern/swarms/`** holds your presets for every project. A file named after a
  built-in (`jury.json`) replaces it.
- **`<workspace>/.agent-intern/swarms/`** holds presets for one project. These arrive with whatever
  repo you cloned, so they get less trust: they cannot replace a built-in or one of yours, and their
  members cannot ask for more than read-only.

```json
{
  "description": "Proposal review panel: our team's three criteria",
  "kind": "jury",
  "brief": "Evaluate the proposal as a member of the review panel.",
  "members": [
    {"role": "Technical juror", "backend": "codex", "brief": "Judge the method and plan."},
    {"role": "Impact juror", "backend": "antigravity", "brief": "Judge who benefits and how much."},
    {"role": "Cost juror", "backend": "cursor", "model": "auto", "brief": "Judge the cost and effort."}
  ],
  "rubric": [
    {"id": "excellence", "label": "Excellence", "weight": 0.4, "guide": "Is the approach sound and new?"},
    {"id": "impact", "label": "Impact", "weight": 0.35},
    {"id": "implementation", "label": "Implementation", "weight": 0.25}
  ],
  "scale": [1, 5],
  "disagree_at": 2,
  "synthesis": "Give the table, then a go / no-go recommendation with the three main reasons."
}
```

| Key | Meaning |
|---|---|
| `kind` | `panel` (default) returns each answer. `jury` also needs a `rubric` and returns the score table. |
| `brief` | Required. What the whole panel is for. |
| `members` | 2 to 8 of `{role, backend, brief?, model?, sandbox?}`. Roles must be unique. `sandbox` defaults to `read-only`. |
| `answer_format` | Panels only: how each member should lay out its answer. |
| `rubric` | Juries only: `{id, label?, weight?, guide?}` per criterion. Weights are relative. |
| `scale`, `disagree_at` | Juries only: the score range (default `[1, 10]`) and the spread that earns a ⚠ (default `3`). |
| `timeout_s` | Per-member timeout, 30 to 3600 s (default 240). |
| `synthesis` | What Claude should do with the answers. |

A broken file doesn't stop the others from loading: `swarm_presets` lists it with the reason it was
skipped.
