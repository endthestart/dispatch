# Dispatch

Use your coding assistant as a project manager. You approve the plan, workers implement it in clean sessions, and a separate verifier examines the result. The manager reviews the evidence, requests corrections and escalates unresolved work.

## Choose your assistant

| Install | Start | Worker order |
| --- | --- | --- |
| [Codex](INSTALL.md#codex) | Dispatch Manager skill or **Dispatch on** with trusted hooks | Terra → Sol → Astra → Astra Extra High |
| [Claude Code](INSTALL.md#claude-code) | `claude --agent dispatch:manager` | Haiku → Sonnet → Opus |
| [OpenCode v2](INSTALL.md#opencode-v2) | Select **dispatch** | Model IDs supplied at installation |
| [Pi](INSTALL.md#pi) | Begin a prompt with **Dispatch on.** | Set `DISPATCH_MODELS` or use the current model |

Each integration runs independently. You need only your chosen assistant and its configured model access. No shared server or other coding CLI is required. The GitHub repository keeps its original name so existing Codex installations keep working.

## Try a task

After starting the manager, give it a goal and a check you can observe.

> Add CSV export for filtered invoices. Always include the header, even with zero matches. Show me the plan, worker choices and tests before implementation.

Review the plan and say “Approved, proceed” or revise the scope. You can ask for status, pause, cancel or request a revised plan. Model access and usage charges follow your assistant's settings.

![Dispatch workflow showing owner approval, implementation, independent verification, and the manager’s choice to accept, correct, escalate or report a blocker](docs/dispatch.png)

[Download the interactive workflow](https://github.com/endthestart/codex-dispatch/raw/refs/heads/main/docs/dispatch.html) and open it in a browser. Select **Correction** to follow a fix by the same worker or **Escalation** to follow a handoff to a fresh worker. Both paths return to independent verification.

The diagram follows the [manager instructions](workflow/manager.md). Its [Archify source](docs/dispatch.workflow.json) and [viewer license](docs/ARCHIFY-LICENSE.txt) are included.

## Choose a worker strategy

The manager breaks work into independently testable tasks. New workers get a concise brief in a fresh context when supported. Corrections go back to the same worker. Escalations start a fresh worker with the verified partial work, failing checks and previous fixes.

| Codex profile | Worker order |
| --- | --- |
| Economy (default) | Terra High → Sol High → Astra High → Astra Extra High |
| Balanced | Sol High → Astra High → Astra Extra High |
| Quality | Astra High → Astra Extra High |

**Lowest first** starts each new task at the first available approved step. An escalation on one task never raises the starting model for the next. For a shorter ladder, say “Use only Terra High, Sol High and Astra High, in that order.”

**Adaptive** is opt-in. Say “Use adaptive routing with Economy. Explain each higher start in the plan.” The manager narrows the task first. A cross-service race condition might warrant an Astra investigation while a routine test fixture still starts on Terra. You can change any proposed start before approval. Extra High stays in reserve unless explicitly requested.

## How the manager handles failures

| Observation | Next action |
| --- | --- |
| A worker was interrupted without usable results | Inspect partial changes and retry safely at the same step. Allow up to three retries across the task. |
| Evidence is missing | Request evidence before asking for edits. |
| A check exposes a specific defect | Give the same worker a targeted correction. Independently recheck the result. |
| The defect is fixed but a different, limited issue remains | Allow a second correction at this step only after verified progress. |
| The same defect remains or the worker is stuck | Escalate to the next approved step. Fix an incorrect brief before escalating. |
| Access, a prerequisite or an owner decision is missing | Report the blocker and the smallest decision needed. |

The default limit is **three corrections across a task**, with at most two per model and effort setting. Each correction counts when assigned. Resuming an interrupted correction spends a retry only. After three corrections the manager can still make one initial assignment at each remaining approved step. Codex Economy therefore allows at most seven implementation assignments plus up to three interruption retries per task. Verification is separate. A failed check never becomes a pass because a limit was reached.

The manager tracks these counts in the chat. The plugin has no durable scheduler, enforced time limit or hard spending cap. Each host applies its own tool restrictions. Actual routing depends on the host and model access.

## Development and tests

[workflow/manager.md](workflow/manager.md) defines the common behavior. Host routing and role instructions live alongside it. Run `python3 scripts/build.py` after editing them. Commit the generated files too so each integration ships with its own complete prompts. No build step runs during normal use.

```sh
python3 scripts/build.py --check
python3 -B -m unittest discover -s tests -v
python3 -B tests/hosts.py claude opencode pi
```

The unit suite includes a Codex CLI installation and discovery test. The last command accepts one or more installed CLIs. It uses separate temporary homes, dummy credentials and a local scripted model endpoint. Each test installs only that host's files, delegates a file write, resumes the worker for a correction, checks a separate verifier read and starts a fresh worker on a different model. These are integration tests of the tools and session boundaries. They do not measure live model judgment or provider availability.

Tested on macOS with Codex CLI 0.171.0, Claude Code 2.1.245, OpenCode 2.3.2 and Pi 0.85.0.
