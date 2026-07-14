"""
The core agent loop.

This is deliberately framework-free. The point of Week 1 is to see exactly
what LangGraph / CrewAI / etc. are doing under the hood, so there's no
magic here -- just a while loop, a list of messages, and tool dispatch.

The loop:
  1. Send the conversation so far to Claude, along with tool definitions.
  2. If Claude's response contains tool_use blocks, execute each tool
     locally, and append the results as a new user message.
  3. If Claude's response has no tool_use blocks, it's done -- return
     the final text.
  4. Repeat, up to a hard iteration cap (guardrail against runaway loops).
"""

import anthropic

from agent.tools import TOOL_DEFINITIONS, execute_tool


MODEL = "claude-sonnet-4-5"  # swap for whichever model you have access to
MAX_ITERATIONS = 15  # guardrail: hard stop even if the model keeps calling tools


class AgentRun:
    """Tracks one end-to-end agent run: full message history + a tool-call log."""

    def __init__(self):
        self.messages = []
        self.tool_log = []  # list of dicts: {"tool": name, "input": {...}, "result": "..."}

    def log_tool_call(self, name, tool_input, result):
        self.tool_log.append({"tool": name, "input": tool_input, "result": result})
        print(f"  [tool] {name}({tool_input}) -> {result[:200]!r}")


def run_agent(task: str, system_prompt: str, base_dir: str) -> AgentRun:
    """
    Run the agent loop on a single task.

    task: the natural-language instruction, e.g. "fix the failing test in calculator.py"
    system_prompt: sets the agent's role and constraints
    base_dir: the directory the agent's file/shell tools are sandboxed to
    """
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from env
    run = AgentRun()
    run.messages.append({"role": "user", "content": task})

    for iteration in range(1, MAX_ITERATIONS + 1):
        print(f"\n--- iteration {iteration} ---")

        response = client.messages.create(
            model=MODEL,
            max_tokens=2048,
            system=system_prompt,
            tools=TOOL_DEFINITIONS,
            messages=run.messages,
        )

        # Record the assistant's turn (which may include text + tool_use blocks)
        run.messages.append({"role": "assistant", "content": response.content})

        tool_use_blocks = [b for b in response.content if b.type == "tool_use"]

        if not tool_use_blocks:
            # No tools requested -> the model is done. Print any final text and stop.
            final_text = "".join(b.text for b in response.content if b.type == "text")
            print(f"\n[done] {final_text}")
            return run

        # Execute every requested tool call and collect results as tool_result blocks
        tool_results = []
        for block in tool_use_blocks:
            result_text = execute_tool(block.name, block.input, base_dir=base_dir)
            run.log_tool_call(block.name, block.input, result_text)
            tool_results.append({
                "type": "tool_result",
                "tool_use_id": block.id,
                "content": result_text,
            })

        # Feed the tool results back in as a user turn, then loop
        run.messages.append({"role": "user", "content": tool_results})

    print(f"\n[stopped] hit MAX_ITERATIONS ({MAX_ITERATIONS}) without finishing.")
    return run
