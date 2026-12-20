"""Optional chat-scoped Dispatch mode. No prompt or transcript is persisted."""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile


def respond(event, **fields):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": event, **fields}}))


def key(value):
    return hashlib.sha256(value.encode()).hexdigest()


def main(data):
    event = data.get("hook_event_name")
    session, turn = data.get("session_id"), data.get("turn_id")
    directory = os.environ.get("PLUGIN_DATA")
    if not (directory and session and turn) or data.get("agent_id"):
        return
    state = Path(directory) / "managers" / key(session)
    if event == "UserPromptSubmit":
        command = data["prompt"].strip().partition("\n")[0].strip().casefold()
        if command in {"dispatch off", "dispatch off."}:
            if state.exists():
                state.unlink()
                respond(event, additionalContext="Dispatch mode is off. Stop assigning work and report any active workers.")
            return
        start = command in {"dispatch on", "dispatch on."} or command.startswith("dispatch on. ")
        if not start and not state.exists():
            return
        # Subagents may share a session id. Guard only the owner's current turn.
        state.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with tempfile.NamedTemporaryFile(dir=state.parent, mode="w", delete=False) as output:
            output.write(key(turn))
        os.replace(output.name, state)
        skill = Path(__file__).resolve().parents[1] / "skills/dispatch-manager/SKILL.md"
        respond(event, additionalContext=(
            "Dispatch mode is active in this chat. The owner requested delegation. "
            "The full Dispatch Manager skill follows. It is already loaded.\n"
            + skill.read_text(encoding="utf-8")
        ))
    elif event == "PreToolUse" and data.get("tool_name") in {"Bash", "apply_patch", "Edit", "Write"}:
        try:
            active_turn = state.read_text()
        except FileNotFoundError:
            return
        if active_turn == key(turn):
            respond(event, permissionDecision="deny", permissionDecisionReason=(
                "Dispatch manager turn. Delegate commands and edits to a worker. "
                "Request read-only inspection for evidence."
            ))


if __name__ == "__main__":
    main(json.load(sys.stdin))
