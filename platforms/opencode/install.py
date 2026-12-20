"""Install standalone OpenCode v2 agent files into one project."""

import argparse
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
MARKER = "<!-- Managed by Dispatch for OpenCode -->"
NO_CHILDREN = [{"action": "subagent", "resource": "*", "effect": "deny"}]
READ_ONLY = [
    {"action": action, "resource": "*", "effect": "deny"}
    for action in (
        "edit",
        "shell",
        "generate_image",
        "experimental_image_generate",
        "execute",
        "browser",
    )
]


def agent(description, mode, body, permissions, model=None):
    fields = {"description": description, "mode": mode, "permissions": permissions}
    if model:
        fields["model"] = model
    header = "\n".join(f"{k}: {json.dumps(v)}" for k, v in fields.items())
    return f"---\n{header}\n---\n\n{MARKER}\n{body}"


def render(models):
    if (
        not models
        or len(models) != len(set(models))
        or any(
            not re.fullmatch(
                r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.:/@+-]+(?:#[A-Za-z0-9_.-]+)?", m
            )
            for m in models
        )
    ):
        raise ValueError(
            "Provide distinct provider/model IDs, optionally with #variant"
        )
    workers = {f"dispatch-worker-{i}": model for i, model in enumerate(models, 1)}
    order = " → ".join(f"{name} ({model})" for name, model in workers.items())
    manager = (HERE / "manager.md").read_text().replace("{{WORKERS}}", order)
    files = {
        "dispatch": agent(
            "Plan and delegate work with Dispatch", "primary", manager, READ_ONLY
        ),
        "dispatch-verifier": agent(
            "Inspect files against acceptance criteria",
            "subagent",
            (HERE / "verifier.md").read_text(),
            READ_ONLY + NO_CHILDREN,
            models[0],
        ),
    }
    for name, model in workers.items():
        files[name] = agent(
            f"Dispatch implementation worker on {model}",
            "subagent",
            (HERE / "worker.md").read_text(),
            NO_CHILDREN,
            model,
        )
    return files


def install(project, models, remove=False):
    folder = project / ".opencode/agents"
    if not project.is_dir() or folder.is_symlink() or folder.parent.is_symlink():
        raise ValueError(
            "Choose an existing project with a non-symlinked agent directory"
        )
    files = {} if remove else render(models)
    old = set()
    for path in folder.glob("dispatch*.md"):
        if (
            path.is_symlink()
            or not path.is_file()
            or MARKER not in path.read_text().splitlines()
        ):
            if path.stem in files:
                raise ValueError(f"Refusing to overwrite {path}")
            continue
        if re.fullmatch(r"dispatch(?:-verifier|-worker-[0-9]+)?", path.stem):
            old.add(path)
    if files:
        folder.mkdir(parents=True, exist_ok=True)
    for name, text in files.items():
        path = folder / f"{name}.md"
        if path.is_symlink() or (path.exists() and path not in old):
            raise ValueError(f"Refusing to overwrite {path}")
        path.write_text(text)
        old.discard(path)
        print(f"Installed {path}")
    for path in old:
        path.unlink()
        print(f"Removed {path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--model", action="append", help="Repeat in escalation order")
    action.add_argument("--remove", action="store_true")
    args = parser.parse_args()
    try:
        install(args.project, args.model, args.remove)
    except ValueError as error:
        parser.error(str(error))
