# Dispatch

Use your coding assistant as a project manager. You approve the plan, workers implement it in clean sessions, and a separate verifier examines the result. The manager reviews the evidence, requests corrections and escalates unresolved work.

![Dispatch example. You and the manager agree on a CSV export design. Separate workers implement the writer, button and guide. An independent verifier checks each result. The manager accepts it, requests a correction or escalates.](docs/dispatch.png)

[Download the interactive workflow](https://github.com/endthestart/dispatch/raw/refs/heads/main/docs/dispatch.html) · [Download the portrait graphic](https://raw.githubusercontent.com/endthestart/dispatch/main/docs/dispatch-linkedin.png)

The example assumes the tasks have separate files and an agreed interface. Dispatch uses one writer by default. Independent tasks can run in parallel where supported. Pi runs one child at a time.

## Choose your harness

Install Dispatch in the coding assistant you already use. Each integration runs independently with its own model access. There is no shared server or dependency on another coding assistant.

| Setup | Choose the manager | Choose the workers |
| --- | --- | --- |
| [Codex](INSTALL.md#codex) | Select the chat model and effort. Use the Dispatch Manager skill or **Dispatch on.** with trusted hooks. | Request a profile or an ordered list of models and efforts in chat. |
| [Claude Code](INSTALL.md#claude-code) | Run `claude --agent dispatch:manager --model opus` or choose another manager model. | Approve a profile or a subset of the Haiku, Sonnet and Opus agents. |
| [OpenCode v2](INSTALL.md#opencode-v2) | Select the **dispatch** primary agent and a session model. | Repeat `--model` in escalation order when installing into the project. |
| [Pi](INSTALL.md#pi) | Launch with `pi --model provider/model` and start a prompt with **Dispatch on.** | Set `DISPATCH_MODELS` for the session. Without it, only the current model can be proposed. |

The manager stays on your selected model. An escalation changes who works on **one task**. For example, Astra Extra High can review a project while Terra High writes the code. In Claude Code, Opus can manage while Haiku implements.

## Try a task

After activating the manager, try this prompt in any harness.

> Add CSV export for filtered invoices. Always include the header, even with zero matches. Start each task at the first approved step. Show me the tasks, starting models, escalation order, verifier and tests. Wait for approval before making changes.

Review the plan and say “Approved, proceed” or revise the scope. You can ask for status, pause, cancel or request a revised plan. Model access and usage charges follow your assistant's settings.

For example, if an empty export loses its header, the manager sends that failing case back to the CSV writer. The verifier checks the fix. If the same defect remains, the manager hands the evidence to a fresh worker at the next approved step. The button and guide keep their own model choices.

Open the downloaded workflow in a browser. Select **Correction** or **Escalation** to trace those paths. **Retry** covers an interruption before the worker returns a usable result.

## Choose a worker strategy

The manager breaks work into independently testable tasks. New workers get a concise brief in a fresh context when supported. Corrections go back to the same worker. Escalations start a fresh worker with the verified partial work, failing checks and previous fixes.

### Pick the allowed steps

Codex and Claude Code have named profiles. Read each route from left to right. You can request a shorter route, such as “Use Haiku, then Sonnet. Stop before Opus.”

| Profile | Codex | Claude Code |
| --- | --- | --- |
| Economy | Terra High → Sol High → Astra High → Astra Extra High | Haiku → Sonnet → Opus |
| Balanced | Sol High → Astra High → Astra Extra High | Sonnet → Opus |
| Quality | Astra High → Astra Extra High | Opus only |

In Codex the last step raises reasoning effort on the same Astra model. In Claude Code the names are aliases. Check which models your configuration resolves them to.

OpenCode and Pi use the exact provider IDs you supply. To start with Haiku and escalate to Opus, for example, give the [OpenCode installer](INSTALL.md#opencode-v2) two `--model` arguments or set [Pi’s worker list](INSTALL.md#pi) to `anthropic/claude-haiku-4-5,anthropic/claude-opus-4-6`. Substitute IDs available to your account. With one approved step, workers can make corrections but cannot escalate.

### Pick where each task starts

**Lowest first** is the default across all four harnesses. Each task starts at the first available approved step, even if the previous task escalated. Put the model you want to use most often first. Dispatch follows your order and does not look up prices.

**Adaptive** is opt-in. Say “Use adaptive routing. Explain each higher start in the plan.” The manager tries to narrow the task first. Investigating a race condition across services might justify a stronger model while writing the regression fixture still starts at the first step. You can change any proposed start before approval.

## How the manager handles failures

| Observation | Next action |
| --- | --- |
| A worker was interrupted without usable results | Inspect partial changes and retry safely at the same step. Allow up to three retries across the task. |
| Evidence is missing | Request evidence before asking for edits. |
| A check exposes a specific defect | Give the same worker a targeted correction. Independently recheck the result. |
| The defect is fixed but a different, limited issue remains | Allow a second correction at this step only after verified progress. |
| The same defect remains or the worker is stuck | Escalate to the next approved step. Fix an incorrect brief before escalating. |
| Access, a prerequisite or an owner decision is missing | Report the blocker and the smallest decision needed. |

The default limit is **three corrections across a task**, with at most two per step. Each correction counts when assigned. Resuming an interrupted correction spends a retry only. After three corrections the manager can still make one initial assignment at each remaining approved step.

| Available steps from the starting point | Example | Maximum implementation assignments |
| --- | --- | --- |
| 1 | Claude Code Quality or Pi with one model | 1 initial + 2 corrections = 3 |
| 2 | OpenCode or Pi with two configured models | 2 initial + 3 corrections = 5 |
| 3 | Claude Code Economy or Codex Balanced | 3 initial + 3 corrections = 6 |
| 4 | Codex Economy | 4 initial + 3 corrections = 7 |

These are ceilings. A repeated defect can trigger escalation after one correction. Verification and up to three interruption retries are separate. A failed check never becomes a pass because a limit was reached.

The manager tracks these counts in the chat. The plugin has no durable scheduler, enforced time limit or hard spending cap. Each host applies its own tool restrictions. Actual routing depends on the host and model access.

## Development and tests

The [interactive Archify workflow](docs/dispatch.workflow.json) follows the manager instructions. The [viewer license](docs/ARCHIFY-LICENSE.txt) is included. Both static graphics use [one standalone HTML source](docs/dispatch-overview.html). Capture it at 2× pixel density with a 900 × 650 viewport for the README or 600 × 750 for the portrait version.

[workflow/manager.md](workflow/manager.md) defines the common behavior. Host routing and role instructions live alongside it. Run `python3 scripts/build.py` after editing them. Commit the generated files too so each integration ships with its own complete prompts. No build step runs during normal use.

```sh
python3 scripts/build.py --check
python3 -B -m unittest discover -s tests -v
python3 -B tests/hosts.py claude opencode pi
```

The unit suite includes a Codex CLI installation and discovery test. The last command accepts one or more installed CLIs. It uses separate temporary homes, dummy credentials and a local scripted model endpoint. Each test installs only that host's files, delegates a file write, resumes the worker for a correction, checks a separate verifier read and starts a fresh worker on a different model. These are integration tests of the tools and session boundaries. They do not measure live model judgment or provider availability.

Tested on macOS with Codex CLI 0.171.0, Claude Code 2.1.245, OpenCode 2.3.2 and Pi 0.85.0.
