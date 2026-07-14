"""
Tool definitions + implementations.

Guardrails baked in here (not optional, not the model's choice):
  - Every file/shell tool is confined to `base_dir`. Path traversal
    (e.g. "../../etc/passwd") is rejected before touching the filesystem.
  - The shell tool has a timeout, so a hung command can't hang the agent.
  - Every tool call returns a string (truncated if huge) -- keeps the
    conversation from blowing up on a giant `cat` of a large file.
"""

import os
import subprocess

MAX_OUTPUT_CHARS = 4000
SHELL_TIMEOUT_SECONDS = 30


# ---- Tool schemas (sent to the API so the model knows what's available) ----

TOOL_DEFINITIONS = [
    {
        "name": "list_files",
        "description": "List files in a directory relative to the project root.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Relative path, e.g. '.' or 'tests'"},
            },
            "required": ["path"],
        },
    },
    {
        "name": "read_file",
        "description": "Read the full contents of a file relative to the project root.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Relative file path"},
            },
            "required": ["path"],
        },
    },
    {
        "name": "write_file",
        "description": "Overwrite a file with new contents relative to the project root. "
                        "Use this to apply a fix.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Relative file path"},
                "content": {"type": "string", "description": "Full new file contents"},
            },
            "required": ["path", "content"],
        },
    },
    {
        "name": "run_shell",
        "description": "Run a shell command (e.g. 'pytest -q') inside the project root. "
                        "Use this to run tests and check your work.",
        "input_schema": {
            "type": "object",
            "properties": {
                "command": {"type": "string", "description": "Shell command to execute"},
            },
            "required": ["command"],
        },
    },
]


# ---- Guardrail: resolve + validate any path stays inside base_dir ----

def _safe_path(base_dir: str, relative_path: str) -> str:
    base_dir = os.path.realpath(base_dir)
    candidate = os.path.realpath(os.path.join(base_dir, relative_path))
    if not candidate.startswith(base_dir + os.sep) and candidate != base_dir:
        raise ValueError(f"path escapes sandbox: {relative_path!r}")
    return candidate


def _truncate(text: str) -> str:
    if len(text) > MAX_OUTPUT_CHARS:
        return text[:MAX_OUTPUT_CHARS] + f"\n...[truncated, {len(text)} chars total]"
    return text


# ---- Tool implementations ----

def _list_files(base_dir: str, path: str) -> str:
    target = _safe_path(base_dir, path)
    entries = sorted(os.listdir(target))
    return "\n".join(entries) if entries else "(empty directory)"


def _read_file(base_dir: str, path: str) -> str:
    target = _safe_path(base_dir, path)
    with open(target, "r") as f:
        return _truncate(f.read())


def _write_file(base_dir: str, path: str, content: str) -> str:
    target = _safe_path(base_dir, path)
    with open(target, "w") as f:
        f.write(content)
    return f"wrote {len(content)} chars to {path}"


def _run_shell(base_dir: str, command: str) -> str:
    try:
        result = subprocess.run(
            command,
            shell=True,
            cwd=base_dir,
            capture_output=True,
            text=True,
            timeout=SHELL_TIMEOUT_SECONDS,
        )
        output = f"$ {command}\n(exit code {result.returncode})\n{result.stdout}{result.stderr}"
        return _truncate(output)
    except subprocess.TimeoutExpired:
        return f"$ {command}\nTIMED OUT after {SHELL_TIMEOUT_SECONDS}s"


def execute_tool(name: str, tool_input: dict, base_dir: str) -> str:
    """Dispatch a single tool call. Never raises -- errors come back as text
    so the model can see and react to them, same as a human would see a stack trace."""
    try:
        if name == "list_files":
            return _list_files(base_dir, tool_input["path"])
        elif name == "read_file":
            return _read_file(base_dir, tool_input["path"])
        elif name == "write_file":
            return _write_file(base_dir, tool_input["path"], tool_input["content"])
        elif name == "run_shell":
            return _run_shell(base_dir, tool_input["command"])
        else:
            return f"error: unknown tool {name!r}"
    except Exception as e:
        return f"error: {type(e).__name__}: {e}"
