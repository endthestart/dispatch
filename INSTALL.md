# Install Dispatch

Choose just one integration. Each uses its own host and model account.

## Codex

Use a Codex client with native subagents and a Codex CLI that supports plugins. The optional hooks require Python 3.

```sh
codex plugin marketplace add endthestart/codex-dispatch
codex plugin add dispatch@dispatch-local
codex plugin list --marketplace dispatch-local --json
```

If you already installed the marketplace from a local checkout, keep that installation. Both sources use the same marketplace name.

### Start a project chat

Choose **GPT-6.3 Astra** at **High** or **Extra High** in the composer. In **Settings → Hooks** review the two Dispatch hooks if you want the optional manager guard. Start a fresh chat in the intended project and send a message like this one.

> Dispatch on.
> Use Dispatch Manager. Add CSV export for filtered invoices. Include headers even for zero matches. Show me the plan before implementation. Start each task on GPT-6.1 Terra High. Escalate through GPT-6.2 Sol High, GPT-6.3 Astra High and Astra Extra High as needed.

Replace the invoice task with your objective. The explicit model request lets hosts that require owner-selected models follow the route. For a different route, name the models and reasoning levels you want in order. You can also say “Start automatically after showing the plan.” The selected chat model stays in charge.

Review the proposed checks, scope and routes. Reply “Approved, proceed” or request changes. The manager must review evidence again before accepting. Missing access and missing owner decisions come back to you. More agents and higher effort can increase usage.

- Ask “Show the task status and evidence” for a checkpoint.
- Say “Pause” or “Cancel” to manage active work. Wait for confirmation before switching modes.
- Send **Dispatch off** alone to leave guarded mode. This doesn't undo changes.
- For one task without hooks, select **Dispatch Manager** in the skill picker or invoke `$dispatch:dispatch-manager` and explicitly request subagents. Keep the approved plan and follow-ups in the same thread.

### Make Dispatch the project default

For a project where every new chat should use this workflow, merge the paragraph below into its applicable `AGENTS.md`. It applies to users with the plugin installed. This enables the workflow by instruction. The optional guard still needs **Dispatch on** in each chat.

> In the main chat, use the installed $dispatch:dispatch-manager skill for project work. I am the owner. Plan and review only. Spawn subagents for all execution and independent verification. Wait for plan approval before changes. Start each task on gpt-6.1-terra high. Escalate to gpt-6.2-sol high, gpt-6.3-astra high and finally gpt-6.3-astra xhigh as needed. If you are an assigned worker or verifier, follow your brief without delegating.

### How the guard works

The workflow is a skill. The optional Python 3 hooks add a check on supported tool calls. Review [the hook code](plugins/dispatch/hooks/manager.py) before trusting it. Once trusted, the hooks run locally on submitted prompts and matching tool calls. The activation phrase must be the first line by itself or start the message with “Dispatch on.” followed by a space. The prompt hook loads the manager skill on each active turn. It stores only hashed session and turn identifiers under the plugin data directory. Turning the mode off removes that chat's marker.

The tool hook denies Bash and apply_patch on the marked manager turn. It relies on Codex providing distinct turn IDs or agent identifiers for workers. Missing IDs, other tool paths and untrusted hooks can leave the manager governed by instructions alone. Existing sandbox and approval settings still apply. If the client lacks native delegation, the manager should report the blocker. Inspect worker threads in Codex to verify actual routing.

To remove this copy and its local marketplace, run `codex plugin remove dispatch@dispatch-local` followed by `codex plugin marketplace remove dispatch-local`.

See the official guides for [plugin packaging](https://developers.openai.com/plugins/build/plugins), [subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents) and [hook review](https://learn.chatgpt.com/docs/hooks).

## Claude Code

Install the marketplace and plugin, then start a dedicated manager session in your project.

```sh
claude plugin marketplace add endthestart/codex-dispatch
claude plugin install dispatch@dispatch
claude plugin list
claude --agent dispatch:manager
```

The dedicated manager can delegate and message workers. Its tool list omits editing and shell tools. The plugin provides Haiku, Sonnet and Opus workers and a Haiku verifier with file inspection tools. Choose an approved subset for implementation. Keep transcripts enabled so a worker can resume for corrections. A model alias resolves according to your Claude Code configuration.

In an existing regular chat, `/dispatch:manager` loads the workflow as a skill. That shortcut does not change the current agent’s tool permissions. For role restrictions, start the dedicated manager above.

To update, run `claude plugin marketplace update dispatch` and `claude plugin update dispatch@dispatch`, then restart. To remove, run `claude plugin uninstall dispatch@dispatch` followed by `claude plugin marketplace remove dispatch`.

See [Claude Code subagents](https://code.claude.com/docs/en/sub-agents).

## OpenCode v2

Run these commands from your project. The example assumes a checkout at `~/codex-dispatch`. Use Python 3 for installation only. Substitute model IDs you can access from `opencode models`. Repeat `--model` in order from the initial worker to the last escalation.

```sh
git clone https://github.com/endthestart/codex-dispatch.git ~/codex-dispatch
opencode models
python3 ~/codex-dispatch/platforms/opencode/install.py "$PWD" \
  --model anthropic/claude-haiku-4-5 \
  --model anthropic/claude-sonnet-4-6
opencode debug agents --standalone
opencode run --standalone --agent dispatch "Plan a CSV export. Wait for my approval."
```

For an ongoing conversation open OpenCode in your project, select the **dispatch** primary agent and describe your task. The installer writes self-contained Markdown files in `.opencode/agents/`. It leaves the default agent unchanged. The manager and verifier deny built-in shell and editing actions. The verifier uses your first worker model. Check your own permissions for custom tools. Keep background sessions available for follow-ups. A single configured worker can receive corrections but cannot escalate.

To update, pull the repository and rerun the installer with the desired model list. It replaces files carrying its ownership marker and removes obsolete managed workers. Back up any local customizations. To uninstall, run `python3 ~/codex-dispatch/platforms/opencode/install.py "$PWD" --remove`.

This integration uses [OpenCode v2 agents](https://opencode.ai/docs/agents/) and [v2 permission rules](https://opencode.ai/docs/permissions/).

## Pi

Install the [Pi package](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/packages.md) and choose your available provider/model IDs. The example uses a shell environment variable scoped to this launch.

```sh
pi install git:github.com/endthestart/codex-dispatch
pi list
pi --list-models
DISPATCH_MODELS=anthropic/claude-haiku-4-5,anthropic/claude-sonnet-4-6 pi
```

Start your prompt with **Dispatch on.** followed by a space and your task. Without `DISPATCH_MODELS`, the manager proposes the current model for workers and has no higher step. The extension checks IDs against the available or scoped Pi models. Use full IDs, without effort suffixes. Worker processes use Pi's own configured reasoning defaults.

While active, the manager may call only `dispatch_delegate`. Each new assignment starts an isolated Pi CLI process in the current directory. A follow-up resumes the selected worker's temporary session. Only one child runs at a time. Worker tools are limited to the manager session's enabled built-in file and shell tools. Verifiers receive inspection tools only. Use trusted projects and extensions. Child processes use their own Pi startup configuration and do not inherit arbitrary parent CLI flags. Review [the extension](platforms/pi/index.ts) before installing.

Wait for workers to finish before sending **Dispatch off** alone. Mode and worker IDs are session-local. Dispatch removes temporary transcripts on normal shutdown or deactivation. A crash can leave files under the system temporary directory. Restarted chats need a new activation and a fresh inspection of partial changes.

To update, run `pi update git:github.com/endthestart/codex-dispatch`. To uninstall, run `pi remove git:github.com/endthestart/codex-dispatch`.
