# Facts

Provider facts agents use when choosing models. Facts only, no recommendations:
which model fits a task is the agent's decision, from these facts and the records.
Source: Anthropic's model table, cached 2026-11-03 (via Claude Code's claude-api
reference). Agents can't browse provider docs from a session; if a fact looks
wrong, say so in the retrospective and the user updates this file.

On the user's Max plan, `claude -p` usage draws from the plan's usage windows;
the dollar costs sessions report (`total_cost_usd`) are API-equivalent, and are
what the run's limits count.

| Model | `--model` id | Input $/1M tokens | Output $/1M tokens | Context | Max output |
|---|---|---|---|---|---|
| Claude Fable 5.2 | `claude-fable-5-2` | 8.00 | 40.00 | 1M | 128K |
| Claude Opus 5.5 | `claude-opus-5-5` | 4.00 | 20.00 | 1M | 128K |
| Claude Sonnet 5.5 | `claude-sonnet-5-5` | 2.00 | 10.00 | 1M | 128K |
| Claude Haiku 5.5 | `claude-haiku-5-5` | 0.10 (0.50 above 100K-token prompts) | 0.50 (2.50 above 100K) | 1M | 128K |

Older ids (`claude-opus-5`, `claude-sonnet-5`, `claude-haiku-4-5`, ...) are still
served but cost the same or more than the current ones.

## Local models

None: the user removed the ones offered to agents (2026-12-08). Use the cloud models above.
