# Ceres

Ceres is a harness in which AI agents, working in roles the way a company's staff would, turn an idea into a whole working codebase. Agents do every piece of the work: intake, requirements, team design, tests, building, review, evaluation, merging, acceptance and the retrospective.

This repo holds only what supports the agents: the launcher that runs their sessions, the role and process seeds they start from, the website you watch them from, and a snapshot of what they have learned. No code here writes the product or decides whether it is right.

## How it works

- **You give an idea and limits.** You write a short idea and set the numbers: how much the run may spend, how much one session may spend, how many sessions run at once, and which websites sessions may reach. You answer one question, approving the agents' list of requirements, and otherwise only raise a limit if they ask.
- **Agents decide everything else.** There are no defaults or presets: no fixed model per role, no fixed team shape. The agents choose roles, models and budgets for each task from their own recorded results, and write down why.
- **Nobody judges their own work.** QA writes tests from the requirements without seeing the code. Evaluators run the build from an exact commit. Only commits that pass are merged, and a separate acceptance role decides whether the run delivered.
- **Rules are enforced by containers, not by checking the agents.** Each session is a headless Claude Code run in a fresh Docker container. It sees only the files its role declares, reaches only the domains you allow, and can't spend past your limits. Details: `docs/enforcement.md`.
- **Agents learn.** After each run, a retrospective proposes changes to the team's practice and roles from the records. A librarian adopts them on trial, and later runs keep or roll them back.

The full design is in `docs/architecture.md`.

## What it has built

Every product below was built by agents from a short idea, with no human writing or reviewing code. For the last milestone, each product was judged by an independent reviewer agent that saw only the idea, the code and the quality bar. The bar was "the standard a serious company would put its name on": secure, reliable, polished, maintainable and operable.

| Product | Runs | Cost | Independent review |
|---|---|---|---|
| A home web app | 4 | $72 | Meets the bar |
| A duplicate-file cleaner (command line, Go) | 2 | $40 | Meets the bar; never lost data under about 70 random kills |
| A light-beam puzzle game for the browser | 5 | $107 | Engineering close; falls short as a game: dailies too easy, hard levels repeat one idea |

Costs are what the sessions would cost at API prices. They ran on a Claude subscription.

What that shows: the agents reach solid engineering on their own, and with a blind playtest they can tell when creative design is weak. They can't yet produce good creative design reliably. They also hear from you only at the start and the end, so they can drift from what you meant. Every run, with its cost and what it exposed, is in `docs/runs.md`.

## Requirements

- macOS or Linux. On macOS, setup can install the control room as a background service; elsewhere, use `--no-service` and start it yourself.
- git, [uv](https://docs.astral.sh/uv/), and Docker (Docker Desktop, OrbStack or colima).
- A Claude subscription token from `claude setup-token`. Sessions run on it.
- Optional: a GitHub token, only if you want accepted products pushed to new private GitHub repos.

## Setup

Clone into a folder of its own. Ceres keeps runs and tokens in a `data` folder beside the repo, never inside it:

```
mkdir ceres && cd ceres
git clone <this repo> code
cd code && ./setup.sh
```

`setup.sh` is safe to run again. It:
1. Checks your tools.
2. Builds the session image.
3. Asks for your tokens without echoing them and saves them in `../data/config` (readable only by you). It never overwrites a token that is already set.
4. Creates `../data/runs`, with the agents' shared `library/` and `records/`.
5. On macOS, installs the control room as a background service.

Set `CERES_DATA` to keep the data elsewhere. `./setup.sh --help` lists the options.

A fresh setup starts from `learned/`, a snapshot of what the agents learned across all the runs in `docs/runs.md`: their practice rules, the roles they adopted, and a table of cost and outcome by task and model. It holds no run notes or products. To keep what your own agents learn across machines, pass `--learning OWNER/NAME` with a private GitHub repo. The launcher then saves the library and records there after every run, and restores them first on a new machine.

## Start a run

From the control room (below), or by hand:

1. Make a run folder, e.g. `../data/runs/my-app`.
2. Write its limits in `policy/limits.yaml`. Every key is required; there are no defaults. The keys are listed in `runtime/README.md`.
3. Write your idea in a file, then start the run:

```
uv run runtime/launcher.py start ../data/runs/my-app --idea idea.md --model claude-opus-5-5 --budget 3
```

`--model` and `--budget` are for the first session only, because no agent exists yet to choose them. To change an existing product, add `--from` with an earlier run, a GitHub repo or a local folder; the idea is then the change request.

The product lands in the run's `repos/<name>.git`. Each run also writes `logs/timeline.html`, one page showing every session, its model, cost and reason, and what it wrote.

## Control room

The control room is a website for watching and steering runs from your phone or desktop. It shows each run's progress, cost, requirements and agents, and lets you start a run, answer its question or stop it. It listens only on the addresses you give it, such as your home network and Tailscale, and has no login, so don't expose it to the internet. Details: `control-room/README.md`.

After a reboot, `./run.sh` starts Docker if needed and prints the control room's addresses.

## Layout

| Path | What |
|---|---|
| `runtime/` | The launcher, the session image and the per-run network proxy (`runtime/README.md`) |
| `roles/` | Seed roles, the minimum process every run meets, model facts, and the shapes of the documents agents hand each other |
| `learned/` | What the agents learned, for fresh setups. Refresh with `uv run runtime/launcher.py learned <runs folder>`; never edited by hand |
| `control-room/` | The website (Python API and a prebuilt React UI) |
| `docs/` | Architecture, enforcement, roles, roadmap, every decision and every run, plus the research behind them |

Tests (Docker must be running): `uv run --with pyyaml --with pytest pytest -q runtime control-room`.

## Status

Ceres is a working experiment, not a product. It has run dozens of times on one Mac, and the roadmap and its results are in `docs/roadmap.md`. Runs spend real money or subscription usage: set limits you're comfortable with.
