#!/usr/bin/env python3
"""PreToolUse guard: keep the MAIN session from reading the flaggable attack source.

Reading the code-transformation internals in ``adaptive.py`` / ``instances.py`` (and their
tests) trips the main session's safety classifier and drops the model to a fallback. Those
file *contents* must only be surfaced inside delegated sub-agents, which run their own
classifier on their own isolated context.

This guard blocks only calls that would surface the *contents* of a guarded file from the
main session. Merely naming a guarded file -- in an ``echo``, a description, an ``ls`` or a
``wc``, or as a path argument that is not read -- is allowed, so ordinary planning and
sub-agent briefing are never blocked. (An earlier version denied on the basename appearing
anywhere in the serialized tool input, which blocked plain ``ls``/``echo`` and every call
that named ``test_adaptive.py``; that over-match is what this version fixes.)

Decision rule:
  * A sub-agent call carries a non-empty ``agent_id`` -> always allowed.
  * Read / Edit / Write / Grep whose target path is a guarded file -> denied.
  * Bash that runs a content-reader (cat, sed, grep, git diff, ...) on a guarded file
    -> denied. Bash that only names a guarded file (echo, ls, wc, ...) -> allowed.
  * Anything else -> allowed (no output, exit 0).

Residual gap: a repo-wide ``Grep``/``grep`` with no path could still print a few lines of a
guarded file. That is far less content than a whole-file read (the actual trigger), so it is
left open rather than blocking every broad search.
"""

import json
import os
import re
import sys

# Contents of these files must not reach the main session. Matched by basename; the repo has
# no duplicate basenames. adaptive.py is src/provexp/attacks/adaptive.py; instances.py is
# src/provexp/featuresets/ember2024/instances.py. The adaptive test is delegate-only too (it
# may embed flaggable byte sequences), per the user's decision of 2026-12-23. The broad
# featureset tests (test_ember2024_*.py) are the extractor's tests, not attack internals, so
# they stay readable.
GUARDED = {
    "adaptive.py",
    "instances.py",
    "test_a1_adaptive.py",
}

# Bash tokens that print or open file contents (unlike echo/ls/wc/stat, which do not).
READERS = (
    "cat", "tac", "nl", "sed", "awk", "head", "tail", "less", "more", "most",
    "bat", "view", "vi", "vim", "nvim", "nano", "emacs", "grep", "egrep",
    "fgrep", "rg", "ag", "ack", "xxd", "od", "hexdump", "strings", "diff",
    "colordiff", "python", "python3", "ipython", "pydoc",
)
_READER_RE = re.compile(r"\b(" + "|".join(READERS) + r")\b")
_GITREAD_RE = re.compile(r"\bgit\s+(diff|show|log|blame|grep)\b")

REASON = (
    "Blocked: the main session must not read the contents of the attack internals "
    "(adaptive.py / instances.py and their tests) -- they trip the safety classifier. "
    "Delegate this to a fresh sub-agent (see the `delegate` skill); the sub-agent can "
    "read and edit these files in its own isolated context. Naming the files in an echo, "
    "ls, wc or description is fine -- only reading their contents here is blocked."
)


def _basename(path: object) -> str:
    return os.path.basename(str(path or "").strip())


def _deny() -> None:
    print(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": REASON,
                }
            }
        )
    )


def main() -> int:
    try:
        data = json.loads(sys.stdin.read())
    except Exception:
        return 0  # Can't parse -> don't interfere.

    # Sub-agents carry a non-empty agent_id; let them through untouched.
    if str(data.get("agent_id") or "").strip():
        return 0

    tool = str(data.get("tool_name") or "")
    tool_input = data.get("tool_input") or {}

    if tool in ("Read", "Edit", "Write"):
        if _basename(tool_input.get("file_path")) in GUARDED:
            _deny()
        return 0

    if tool == "Grep":
        if (
            _basename(tool_input.get("path")) in GUARDED
            or _basename(tool_input.get("glob")) in GUARDED
        ):
            _deny()
        return 0

    if tool == "Bash":
        cmd = str(tool_input.get("command") or "")
        if any(name in cmd for name in GUARDED) and (
            _READER_RE.search(cmd) or _GITREAD_RE.search(cmd)
        ):
            _deny()
        return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
