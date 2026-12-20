# Dispatch for Codex

Dispatch turns your Codex chat into a project manager. You approve the plan, workers implement it, and a separate verifier checks the result. The manager reviews the evidence, requests corrections and escalates unresolved work to a stronger model.

![Dispatch workflow showing owner approval, implementation, independent verification, and the manager’s choice to accept, correct, escalate or report a blocker](docs/dispatch.png)

[Download the interactive workflow](https://github.com/endthestart/codex-dispatch/raw/refs/heads/main/docs/dispatch.html) and open it in a browser. Select **Correction** to follow a fix by the same worker or **Escalation** to follow a handoff to a fresh worker. Both paths return to independent verification.

The diagram follows the [manager instructions](plugins/dispatch/skills/dispatch-manager/SKILL.md). Its [Archify source](docs/dispatch.workflow.json) and [viewer license](docs/ARCHIFY-LICENSE.txt) are included.

## Install from GitHub

Use a Codex client with native subagents and a Codex CLI that supports plugins. The optional hooks require Python 3.

```sh
codex plugin marketplace add endthestart/codex-dispatch
codex plugin add dispatch@dispatch-local
codex plugin list --marketplace dispatch-local --json
```

If you already installed the marketplace from a local checkout, keep that installation. Both sources use the same marketplace name.

## Start a project chat

Choose **GPT-6.3 Astra** at **High** or **Extra High** in the composer. In **Settings → Hooks** review the two Dispatch hooks if you want the optional manager guard. Start a fresh chat in the intended project and send a message like this one.

> Dispatch on.
> Use Dispatch Manager. Add CSV export for filtered invoices. Include headers even for zero matches. Show me the plan before implementation. Start each task on GPT-6.1 Terra High. Escalate through GPT-6.2 Sol High, GPT-6.3 Astra High and Astra Extra High as needed.

Replace the invoice task with your objective. The explicit model request lets hosts that require owner-selected models follow the route. For a different route, name the models and reasoning levels you want in order. You can also say “Start automatically after showing the plan.” The selected chat model stays in charge.

Review the proposed checks, scope and routes. Reply “Approved, proceed” or request changes. The manager must review evidence again before accepting. Missing access and missing owner decisions come back to you. More agents and higher effort can increase usage.

- Ask “Show the task status and evidence” for a checkpoint.
- Say “Pause” or “Cancel” to manage active work. Wait for confirmation before switching modes.
- Send **Dispatch off** alone to leave guarded mode. This doesn't undo changes.
- For one task without hooks, select **Dispatch Manager** in the skill picker or invoke `$dispatch:dispatch-manager` and explicitly request subagents. Keep the approved plan and follow-ups in the same thread.

## Choose a worker strategy

The manager breaks work into independently testable tasks. New workers get a concise brief in a fresh context when supported. Corrections go back to the same worker. Escalations start a fresh worker with the verified partial work, failing checks and previous fixes.

| Profile | Worker order |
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

The default limit is **three corrections across a task**, with at most two per model and effort setting. Each correction counts when assigned. Resuming an interrupted correction spends a retry only. After three corrections the manager can still make one initial assignment at each remaining approved step. Economy therefore allows at most seven implementation assignments plus up to three interruption retries per task. Verification is separate. A failed check never becomes a pass because a limit was reached.

The manager tracks these counts in the chat. The plugin has no durable scheduler, enforced time limit or hard spending cap. The optional hooks guard manager tool use. Actual routing depends on the host and model access.

## Make Dispatch the project default

For a project where every new chat should use this workflow, merge the paragraph below into its applicable `AGENTS.md`. It applies to users with the plugin installed. This enables the workflow by instruction. The optional guard still needs **Dispatch on** in each chat.

> In the main chat, use the installed $dispatch:dispatch-manager skill for project work. I am the owner. Plan and review only. Spawn subagents for all execution and independent verification. Wait for plan approval before changes. Start each task on gpt-6.1-terra high. Escalate to gpt-6.2-sol high, gpt-6.3-astra high and finally gpt-6.3-astra xhigh as needed. If you are an assigned worker or verifier, follow your brief without delegating.

## How the guard works

The workflow is a skill. The optional Python 3 hooks add a check on supported tool calls. Review [the hook code](plugins/dispatch/hooks/manager.py) before trusting it. Once trusted, the hooks run locally on submitted prompts and matching tool calls. The activation phrase must be the first line by itself or start the message with “Dispatch on.” followed by a space. The prompt hook loads the manager skill on each active turn. It stores only hashed session and turn identifiers under the plugin data directory. Turning the mode off removes that chat's marker.

The tool hook denies Bash and apply_patch on the marked manager turn. It relies on Codex providing distinct turn IDs or agent identifiers for workers. Missing IDs, other tool paths and untrusted hooks can leave the manager governed by instructions alone. Existing sandbox and approval settings still apply. If the client lacks native delegation, the manager should report the blocker. Inspect worker threads in Codex to verify actual routing.

## Local installation and verification

From the directory containing this README, run the following to install on another Mac with a compatible Codex CLI.

```sh
codex plugin marketplace add "$PWD"
codex plugin add dispatch@dispatch-local
codex plugin list --marketplace dispatch-local --json
python3 -B -m unittest discover -s tests -v
```

The tests create an isolated Codex home, check actual app-server discovery, and exercise the hook protocol with simulated manager and worker turns. They do not send a model request. The [manager instructions](plugins/dispatch/skills/dispatch-manager/SKILL.md) and [native manifest](plugins/dispatch/.codex-plugin/plugin.json) are the sources. Codex loads a cached copy. Reinstall after changes and review updated hooks.

To remove this copy and its local marketplace, run `codex plugin remove dispatch@dispatch-local` followed by `codex plugin marketplace remove dispatch-local`.

See the official guides for [plugin packaging](https://developers.openai.com/plugins/build/plugins), [subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents) and [hook review](https://learn.chatgpt.com/docs/hooks).
