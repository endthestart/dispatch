"""Generate standalone host prompts. No runtime dependency on this script."""

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "workflow"
CLAUDE = ROOT / "plugins/claude-code"


def prompt(host):
    return (
        (SOURCE / "manager.md")
        .read_text()
        .replace("{{ROUTING}}", (SOURCE / f"{host}.md").read_text().strip())
    )


def outputs():
    codex = ROOT / "plugins/dispatch/skills/dispatch-manager/SKILL.md"
    yield codex, (SOURCE / "codex.frontmatter").read_text() + "\n" + prompt("codex")
    yield ROOT / "platforms/pi/manager.md", prompt("pi")
    yield ROOT / "platforms/opencode/manager.md", prompt("opencode")
    for name in ("worker.md", "verifier.md"):
        for host in ("opencode", "pi"):
            yield ROOT / "platforms" / host / name, (SOURCE / name).read_text()
    claude = prompt("claude")
    yield (
        CLAUDE / "skills/manager/SKILL.md",
        """---
name: manager
description: Run the Dispatch manager workflow with isolated workers and independent review.
disable-model-invocation: true
---

"""
        + claude,
    )
    yield (
        CLAUDE / "agents/manager.md",
        """---
name: manager
description: Manage an owner-approved Dispatch plan as the primary agent.
tools: Agent, SendMessage, AskUserQuestion, TaskOutput, TaskStop
model: inherit
---

"""
        + claude,
    )
    for model in ("haiku", "sonnet", "opus"):
        yield (
            CLAUDE / f"agents/{model}.md",
            f"""---
name: {model}
description: Implement an approved Dispatch task using {model}.
tools: Read, Glob, Grep, Edit, Write, Bash
model: {model}
---

"""
            + (SOURCE / "worker.md").read_text(),
        )
    yield (
        CLAUDE / "agents/verifier.md",
        """---
name: verifier
description: Independently inspect the current files and acceptance criteria.
tools: Read, Glob, Grep
model: haiku
---

"""
        + (SOURCE / "verifier.md").read_text(),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for path, text in outputs():
        if args.check:
            if not path.exists() or path.read_text() != text:
                raise SystemExit(f"Stale file: {path.relative_to(ROOT)}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
