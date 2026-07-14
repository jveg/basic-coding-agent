"""
Entrypoint: point the agent at sandbox_repo/ and ask it to fix the failing test.

Usage:
    export ANTHROPIC_API_KEY=sk-ant-...
    pip install -r requirements.txt
    python -m agent.main
"""

import os

from agent.loop import run_agent

SYSTEM_PROMPT = """\
You are a careful software engineering agent. You have tools to list files, \
read files, write files, and run shell commands, all scoped to a single project \
directory.

Your job: diagnose and fix failing tests. Always:
1. Look around with list_files / read_file before changing anything.
2. Run the test suite first to see the actual failure.
3. Make the smallest change that fixes the failure.
4. Re-run the tests to confirm the fix works before declaring done.
5. If you cannot fix it after a reasonable number of attempts, explain why \
instead of guessing randomly.
"""

BASE_DIR = os.path.join(os.path.dirname(__file__), "..", "sandbox_repo")

TASK = "Run the test suite in this project (use: python -m unittest discover -s tests -v) " \
       "and fix any failing tests. Report what was wrong and what you changed."


if __name__ == "__main__":
    run = run_agent(task=TASK, system_prompt=SYSTEM_PROMPT, base_dir=BASE_DIR)

    print("\n=== TOOL CALL LOG ===")
    for i, entry in enumerate(run.tool_log, 1):
        print(f"{i}. {entry['tool']}({entry['input']})")
