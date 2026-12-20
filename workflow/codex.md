Use the owner's ordered model and effort list when supplied. Otherwise propose a profile. Each entry is one step.

| Profile | Ordered steps |
| --- | --- |
| Economy (default) | Terra High → Sol High → Astra High → Astra Extra High |
| Balanced | Sol High → Astra High → Astra Extra High |
| Quality | Astra High → Astra Extra High |

Terra = gpt-6.1-terra, Sol = gpt-6.2-sol, Astra = gpt-6.3-astra. High = high, Extra High = xhigh. Raising Astra's effort keeps the same model.

Use native Codex subagents. Set fork_turns="none" when supported, particularly for model overrides. Reserve Extra High for escalation unless explicitly requested.
