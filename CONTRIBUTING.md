# Contributing to agent-intern

Thanks for helping. Here are the most useful contributions, roughly in order of impact:

1. **Verify a backend nobody has verified.** No real model has answered through Grok Build, Kimi
   Code or Muse Code yet. If you have any of those subscriptions, filing
   [one verification issue](https://github.com/SinanTufekci/agent-intern/issues/new?template=backend_verification.yml)
   takes about a minute and is worth more than any code change.
2. **Report upstream drift.** The CLIs behind the bridge update themselves, so most breakage is a CLI
   that changed, not a bridge bug. [A bug report](https://github.com/SinanTufekci/agent-intern/issues/new?template=bug_report.yml)
   that includes the output of `uvx agent-intern doctor --verbose` and the CLI's version usually pins it down straight away.
3. **Confirm macOS and Linux.** Development happens on Windows. CI runs on all three platforms, but
   only against fakes, so a real run elsewhere is very welcome.
4. **Code.** For anything bigger than a small fix, open an issue or a
   [discussion](https://github.com/SinanTufekci/agent-intern/discussions) first.

## Development setup

```bash
git clone https://github.com/SinanTufekci/agent-intern.git
cd agent-intern
pip install -e ".[dev]"
```

Before pushing, run the same three checks CI runs:

```bash
ruff check .
ruff format --check .
pytest test_server.py test_swarm.py test_codex.py test_copilot.py test_cursor.py \
       test_grok.py test_kimi.py test_opencode.py test_proc_tree.py test_muse.py \
       test_presets.py test_doctor.py test_claude.py test_stats.py -q
```

These unit tests are offline: they use fake CLIs and spend no quota. `test_smoke.py` is different.
It's a live script that makes real calls on your own subscription, so run it by hand
(`python test_smoke.py`) and don't pass it to pytest.

## Things that will bite you

- **The layout is flat, and packaging is hand-listed.** Every runtime module sits at the repo root and
  has to be named in `py-modules` in `pyproject.toml`, or it's left out of the wheel. 0.30.1 shipped
  that way and could not start. `test_every_runtime_module_is_listed_in_py_modules` catches it now.
- **CI lists test files one by one.** A new `test_*.py` won't run in CI until you add it to
  `.github/workflows/ci.yml` (and to the pytest command above).
- **Each backend is two modules.** `<name>_bridge.py` drives the CLI; `<name>_tools.py` holds its MCP
  tools (`*_ask`, `*_continue`, `*_status`) and its watch runner. Antigravity's tools are in
  `antigravity_tools.py`, but its bridge (everything that drives agy) is still in `server.py`, next
  to the helpers everything shares; the cross-backend swarm tools are in `swarm_tools.py`. A tool
  module calls those helpers as `server.<name>`, looked up at call time, so a test that patches
  `server.<name>` still reaches it. `server.py` imports the tool modules at its end, in the order
  clients list the tools, and answers `server.<name>` for everything in their `__all__`. A new tool
  module goes in `server._TOOL_MODULES`; a test fails if one is missing.
- **The watch viewer is `watch_server.py`** (its page is `watch_ui.py`). `server.py` re-imports its
  names, so `server._watch_begin` and the rest still work, but code inside `watch_server.py` calls
  its own names: to change what it sees, patch `watch_server.<name>`, not `server.<name>`.
- **The watch pages share one local server**, `watch_server.py`: single runs at `/`, `swarm_watch.py`'s under
  `/swarm/`, `stats_page.py`'s at `/stats`, and `hub_page.py`'s at `/hub`, which frames the others. Their look and shared
  script are in `watch_ui.py`.
- **Usage statistics are `stats.py`, `stats_tools.py` and `stats_page.py`.** One FastMCP middleware
  (`stats_tools.StatsMiddleware`, added in `server.py`) records every delegated call as a line of
  numbers in `~/.agent-intern/stats.jsonl`: never a prompt, an answer, a path or raw error text, only
  a category. `stats.py` imports nothing from this repo, so `proc_tree.py` and the bridges can call
  `stats.note_*` (exit code, timeout, tokens); those calls never raise, and outside a recorded call
  (a swarm worker thread, say) they do nothing. A new backend needs no stats code beyond tools named
  `<backend>_ask`, `_continue` or `_image`; a tool that isn't delegation (a `*_status`) isn't recorded.
- **Unit tests can't start a real CLI.** `conftest.py` fails any test that starts an agent CLI or
  opens a browser, even if the code under test swallowed the error. A test that runs a real CLI on
  purpose is marked `@pytest.mark.real_cli`.
- **The bridges are near-parallel.** There are nine modules that spawn a CLI: `server.py`,
  `swarm.py` and the seven `*_bridge.py` files. They share their spawn, timeout and parse shapes, so a
  bug in one is usually in all of them. Fix it everywhere, and prefer hoisting the fix into a shared
  module, the way `proc_tree.py` holds the process-tree kill.
- **Test on three OSes.** CI runs Ubuntu, macOS and Windows. Watch for POSIX-only assumptions in
  tests, such as case-insensitive paths, `os.path.normcase`, shell quoting and signals.
- **Plugin skills are prose, but they're tested.** Each skill under `plugin/skills/` may only name
  tools the server actually registers.

## Releasing (maintainers)

A release writes the version into five places: `pyproject.toml`, `server.__version__`, `server.json`
(both fields), `plugin/.claude-plugin/plugin.json` and the `agent-intern==X.Y.Z` pin in
`plugin/.mcp.json`. A test keeps them in step. Add a
`CHANGELOG.md` entry, push, wait for CI to go green, then push a `vX.Y.Z` tag. From there the
workflows publish to PyPI (after importing the built wheel in a clean venv), list the release in the
MCP Registry, and cut the GitHub Release.
