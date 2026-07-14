# Coding Agent — Week 1: Raw Tool-Use Loop

A framework-free agent that can read files, write files, run shell commands,
and list directories, all scoped to a single sandboxed project directory.
Point it at a repo with a failing test and it will investigate, fix, and
re-verify — the same core loop that LangGraph, CrewAI, and every other
agent framework wraps in more machinery.

No framework is used on purpose. The goal of this project is to understand
exactly what's happening on every iteration before adding abstraction on
top of it in later weeks.

## How it works

1. `agent/loop.py` — the loop itself: send messages + tool defs to Claude,
   check the response for `tool_use` blocks, execute them, feed results
   back, repeat. Hard-capped at `MAX_ITERATIONS` so a confused model can't
   run forever.
2. `agent/tools.py` — four tools (`list_files`, `read_file`, `write_file`,
   `run_shell`), each sandboxed to a `base_dir` so the agent can't touch
   anything outside the target project. Path traversal is explicitly
   rejected, not just discouraged.
3. `agent/main.py` — entrypoint. Points the agent at `sandbox-repo/`, a
   tiny calculator module with one deliberate bug (`divide` uses integer
   division instead of float division), and a test suite that catches it.

## Setup

```bash
cd basic-coding-agent
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...   # get one at console.anthropic.com
```

## Run it

```bash
python -m agent.main
```

You should see the agent:
1. List files in `sandbox-repo/` to orient itself.
2. Run `python -m unittest discover -s test -v` and see `test_divide` fail.
3. Read `calculator.py`, spot the `//` where `/` should be.
4. Write the fix.
5. Re-run tests to confirm all 6 pass.
6. Report what it found and changed.

Every tool call is printed live, and a full log is available on
`run.tool_log` if you want to inspect it programmatically.

## Verify the bug/test setup manually (optional, no API key needed)

```bash
cd sandbox-repo
python -m unittest discover -s test -v
# should show 5 passed, 1 failed (test_divide)
```

## What to try next (this is the point of the exercise, not just running it once)

- **Break something harder.** Introduce a bug that needs 2-3 tool calls to
  diagnose (e.g. a bug in one function that only shows up via a test of a
  *different* function that calls it). Watch how many iterations it takes
  and whether it goes down a wrong path first.
- **Remove a guardrail on purpose** (e.g. drop the `MAX_ITERATIONS` cap or
  the sandbox path check) and see what breaks. Put it back. This is the
  fastest way to actually understand why the guardrail matters, rather
  than just taking it on faith.
- **Log failures, not just successes.** Once you've run it against 4-5
  different bugs, write down which ones it solved cleanly, which ones it
  took multiple attempts on, and which (if any) it couldn't solve. That
  becomes the "what didn't work" section of your project README — the
  part that actually reads well to a hiring manager.

## Roadmap (matches the 4-week plan)

- **Week 1 (this repo):** raw agent loop, tool-use mechanics, guardrails.
- **Weeks 2-3:** point this same loop at a real small repo (pick something
  from your own GitHub, or a small open-source project) with a real test
  suite, and let it fix real, unseeded bugs. Document success/failure
  patterns.
- **Week 4:** write a small eval harness — 10-15 seeded bugs of different
  types, a pass/fail script, and a short write-up of failure clusters
  (e.g. "struggles with bugs that span multiple files" or "over-edits
  when the fix should be one line").
