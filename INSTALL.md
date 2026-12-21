# Install Dispatch

Choose your harness and follow only its section. Each installation uses that harness’s own credentials, permissions and models.

[Codex](#codex) · [Claude Code](#claude-code) · [OpenCode v2](#opencode-v2) · [Pi](#pi)

**Before you approve work**, ask the manager to show the starting model for each task, the allowed escalations, the verifier and the checks. Compare those choices with your account access. The examples below are replaceable. See [worker strategies and limits](README.md#choose-a-worker-strategy) for profiles, adaptive routing and correction limits.

## Codex

### Install and check

Use a Codex client with native subagents and a Codex CLI that supports plugins. The optional hooks require Python 3.

**From GitHub**, register the marketplace once.

```sh
codex plugin marketplace add endthestart/dispatch
```

**From a local checkout**, use this command instead. Run it from the repository root. If you move the checkout later, run it again from the new location.

```sh
codex plugin marketplace add "$PWD"
```

Both sources register as `dispatch-local`. For a new installation, add the plugin and check the result.

```sh
codex plugin add dispatch@dispatch-local
codex plugin list --marketplace dispatch-local --json
```

Look for `dispatch@dispatch-local` with `installed` and `enabled` both true. After moving a local checkout, check that `marketplaceSource.source` points at its new root.

### Choose models and start

Choose the manager in the composer. For example, use **GPT-6.3 Astra** at **High** or **Extra High**. For the optional manager guard, review and trust the two Dispatch hooks in **Settings → Hooks**. Start a fresh project chat.

> Dispatch on. Use subagents to add CSV export for filtered invoices. Include headers even for zero matches. Start each task on Terra High. Escalate to Sol High, Astra High and finally Astra Extra High if needed. Show me the plan and wait for approval.

This is the default Economy route. If your client requires exact model requests, include the following IDs and efforts in your prompt. Omit any unavailable steps.

| Step | Model ID | Reasoning effort |
| --- | --- | --- |
| Terra High | `gpt-6.1-terra` | `high` |
| Sol High | `gpt-6.2-sol` | `high` |
| Astra High | `gpt-6.3-astra` | `high` |
| Astra Extra High | `gpt-6.3-astra` | `xhigh` |

The manager reserves Extra High for escalation unless you explicitly request it as a starting step. It should send verification to a separate read-only subagent at the lowest suitable approved step. Inspect worker threads to confirm the actual models and efforts.

Without hooks, select **Dispatch Manager** in the skill picker or invoke `$dispatch:dispatch-manager` and explicitly request subagents. Keep follow-ups in that thread.

### Make Dispatch the project default

To request the workflow in every new project chat, merge this paragraph into the applicable `AGENTS.md`. Each user needs the plugin installed. The optional guard still needs **Dispatch on** in each chat.

> In the main chat, use the installed $dispatch:dispatch-manager skill for project work. I am the owner. Plan and review only. Spawn subagents for all execution and independent verification. Wait for plan approval before changes. Start each task on gpt-6.1-terra high. Escalate to gpt-6.2-sol high, gpt-6.3-astra high and finally gpt-6.3-astra xhigh as needed. If you are an assigned worker or verifier, follow your brief without delegating.

### Guard and session controls

If Codex marks either hook as **modified**, review the [hook definitions](plugins/dispatch/hooks/hooks.json) and [Python script](plugins/dispatch/hooks/manager.py). Open **Settings → Hooks** or run `/hooks` in the Codex CLI. Review both `UserPromptSubmit` and `PreToolUse` before trusting them. Until then, use the skill directly.

The prompt hook recognizes **Dispatch on** on its own first line or **Dispatch on.** followed by a space and your task. It loads the manager skill on each active turn and stores hashed session and turn identifiers under the plugin data directory.

On marked manager turns the tool hook denies `Bash`, `apply_patch`, `Edit` and `Write`. It relies on distinct turn IDs or agent identifiers for workers. Missing IDs, other tool paths and untrusted hooks can leave the manager governed by instructions alone. Existing sandbox and approval settings still apply.

Wait for active workers to finish or confirm cancellation. Send **Dispatch off** alone to clear the chat marker. Existing changes remain.

### Update or remove

For GitHub installs run `codex plugin marketplace upgrade dispatch-local`. For local installs update your checkout. Then run `codex plugin add dispatch@dispatch-local` again and check the installed version. Review any changed hooks.

To uninstall, run `codex plugin remove dispatch@dispatch-local` followed by `codex plugin marketplace remove dispatch-local`.

See the official guides for [plugin packaging](https://developers.openai.com/plugins/build/plugins), [subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents) and [hook review](https://learn.chatgpt.com/docs/hooks).

## Claude Code

### Install and check

```sh
claude plugin marketplace add endthestart/dispatch
claude plugin install dispatch@dispatch
claude plugin list
```

Check that `dispatch@dispatch` is enabled. Keep transcripts enabled so the manager can resume the same worker for a correction.

### Choose models and start

Start the dedicated manager in your project. This example selects Opus for the manager. Omit `--model opus` to use your session default.

```sh
claude --agent dispatch:manager --model opus
```

> Use Economy for CSV export. Start with Haiku, then escalate to Sonnet and Opus if needed. Include headers even with zero matches. Show me the plan and wait for approval.

The plugin provides `dispatch:haiku`, `dispatch:sonnet` and `dispatch:opus` workers. Balanced starts on Sonnet. Quality uses Opus alone. You can also name a subset in the prompt. The independent `dispatch:verifier` always requests Haiku, even with Quality. Check Haiku access separately if you limit worker models. Your [Claude Code model configuration](https://code.claude.com/docs/en/model-config) determines which model each alias resolves to.

### Guard and session controls

The dedicated manager can delegate and message workers. Its tool list omits editing and shell tools. The verifier has only Read, Glob and Grep. Writers run the approved tests. In an existing regular chat, `/dispatch:manager` loads the workflow as a skill and retains the current agent’s tool permissions. For the dedicated restrictions use the launch command above.

### Update or remove

Run `claude plugin marketplace update dispatch` and `claude plugin update dispatch@dispatch`, then restart. To uninstall, run `claude plugin uninstall dispatch@dispatch` followed by `claude plugin marketplace remove dispatch`.

See [Claude Code subagents](https://code.claude.com/docs/en/sub-agents).

## OpenCode v2

### Install and check

Run these commands from the **project you want Dispatch to manage**. Set `DISPATCH_ROOT` to the Dispatch checkout. The example clones it only if that directory is absent. Python 3 is needed only for the installer.

```sh
DISPATCH_ROOT="$HOME/Development/dispatch"
test -d "$DISPATCH_ROOT" || git clone https://github.com/endthestart/dispatch.git "$DISPATCH_ROOT"
opencode models
```

Choose distinct IDs from your model list. Repeat `--model` in worker order. This example installs a Haiku worker, an Opus worker and a verifier that uses the first worker’s model. The installer also accepts `provider/model#variant` where supported.

```sh
python3 "$DISPATCH_ROOT/platforms/opencode/install.py" "$PWD" \
  --model anthropic/claude-haiku-4-5 \
  --model anthropic/claude-opus-4-6
opencode debug agents --standalone
```

Look for `dispatch`, `dispatch-worker-1`, `dispatch-worker-2` and `dispatch-verifier`. These self-contained files live in `.opencode/agents/`. The project’s default agent stays unchanged.

### Choose models and start

For an ongoing chat, open OpenCode in your project, select the **dispatch** primary agent and choose the manager model. The session’s model is independent of the installer’s worker list. For a planning-only check with Sonnet as manager, run the following command.

```sh
opencode run --standalone --agent dispatch --model anthropic/claude-sonnet-4-6 \
  "Plan CSV export with headers even for zero matches. Show the installed worker order and verifier. Stop after the plan."
```

### Guard and session controls

The manager and verifier deny built-in shell and editing actions. Check your own permissions for custom tools. Keep child sessions available for follow-up corrections. A single installed worker has no escalation step.

### Update or remove

Pull the checkout and rerun the installer with the full desired worker list to update the agents or change models. It replaces managed files and removes obsolete managed workers. Back up any customizations first. To uninstall, run `python3 "$DISPATCH_ROOT/platforms/opencode/install.py" "$PWD" --remove` from the target project with `DISPATCH_ROOT` set as above.

See [OpenCode agents](https://opencode.ai/docs/agents/), [models](https://opencode.ai/docs/models/) and [permission rules](https://opencode.ai/docs/permissions/).

## Pi

### Install and check

Review [the extension](platforms/pi/index.ts) before installing the [Pi package](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/packages.md).

```sh
pi install git:github.com/endthestart/dispatch
pi list
pi --list-models
```

Check that the package appears and your chosen models are available. Combine each provider and model ID as `provider/model`.

### Choose models and start

Launch Pi in your project. This command selects Sonnet as manager and Haiku → Opus as the worker order for this session. Replace the IDs with models from your Pi account.

```sh
DISPATCH_MODELS=anthropic/claude-haiku-4-5,anthropic/claude-opus-4-6 \
  pi --model anthropic/claude-sonnet-4-6
```

> Dispatch on. Plan CSV export with headers even for zero matches. Show the available worker order, unavailable models and proposed verifier. Wait for approval.

Use comma-separated IDs without reasoning suffixes in `DISPATCH_MODELS`. Worker processes use Pi’s own configured reasoning defaults. The extension filters the list against available models or the session’s scoped models. The verifier can use the lowest suitable approved model. If you omit the variable, the manager must request approval to use the current model for workers. With only one available model, escalation is unavailable.

### Guard and session controls

While active, the manager may call only `dispatch_delegate`. Each new assignment starts an isolated Pi CLI process in the current directory. A correction resumes the selected worker’s temporary session. Only one child runs at a time. Worker tools are limited to the manager session’s enabled built-in file and shell tools. Verifiers receive inspection tools only. Use trusted projects and extensions. Child processes use their own Pi startup configuration and do not inherit arbitrary parent CLI flags.

Wait for workers to finish before sending **Dispatch off** alone. Mode and worker IDs are session-local. Dispatch removes temporary transcripts on normal shutdown or deactivation. A crash can leave files under the system temporary directory. Restarted chats need a new activation and a fresh inspection of partial changes.

### Update or remove

Run `pi update git:github.com/endthestart/dispatch` to update or `pi remove git:github.com/endthestart/dispatch` to uninstall.

## Review the first plan

1. Confirm each task has an observable result, a starting model and a check. If the host cannot delegate or a required model is missing, resolve that before approving.
2. Reply “Approved, proceed” or adjust the scope. You can authorize an automatic start in advance. Ask “Show the task status and evidence” for a checkpoint. Say “Pause” to stop new assignments or “Cancel” to stop active work and wait for confirmation.
3. Check the final report for changed files, tests, verifier findings and unresolved issues. In Claude Code, OpenCode and Pi, the verifier inspects files. The writer reports shell test results separately.
