# What we're building

A cloud-only, efficient, purely agentic harness: agents, in roles, create whole
codebases. All the work (planning, coding, testing, reviewing, validating) is
done by agents.

The only code in this repo supports the agents: the orchestration, the role and
work-scope declarations, and the tools and runtime they act through. No code
here writes the product's code or decides whether it's correct.

No defaults or presets: no preset model per role, team shape, routing rule or
escalation policy in code or config. Agents evaluate and choose which roles and
models fit each task (by trial runs and their own recorded results), and record why.
Code holds only facts (prices, limits) and limits the user sets (budgets).

Phases: cloud first, until it proves feasible. Hybrid (some roles on local
models) comes after, and stays agentic-only: it must work through the same roles
and runtime, with no code added to make up for weaker models. Keep the model
behind each role a declaration, so hybrid needs no redesign.

Not this:
- local-only, or code tuned around weak-model limits;
- hand-written gates, checks, probes, lint rules or plan repairs that judge or
  fix the agents' output (the old attempt's approach);
- prompt patches written to work around one app's bugs.

# The old attempt

The previous attempt is not in this repo: it is kept in the owner's private archive repo (`main` up to
`3766f12`), with this repo's history before it went public. It is not what we are building: its design,
structure and conventions are not the spec. Borrow a concept only when it fits
and say in one line what you took and why; treat its code as unvetted.

# Docs

Read these before working; keep them current as decisions change.

- `docs/architecture.md`: principles, pieces, the team unit, the flow
- `roles/artifacts.md`: the documents agents hand each other (seed: copied into every run)
- `docs/roles.md`: role declarations, the seed role, independence rules
- `docs/enforcement.md`: which platform settings enforce which rules
- `docs/roadmap.md`: the plan: milestones in order, each with how it is proven
- `docs/decisions.md`: decisions made, and open ones to settle with the user
- `docs/runs.md`: what each run did, cost, and what it exposed
- `docs/research/`: the research reports behind all of it

Code: `runtime/` (launcher, session image, proxy), `control-room/` (the user's
website), `roles/` (seeds), `learned/` (a snapshot of what agents learned, for fresh homes; never
edited by hand), `setup.sh`. Overview: `README.md`.

# Working together

- Practice (`library/process/practice.md`) and adopted roles belong to the
  agents: change them only through their proposals and trials, never by editing
  them from what a run showed. Fix the launcher and seeds only where they break.

- Record every decision in `docs/decisions.md`; open questions go there too and
  are settled with the user, not guessed.
- Anything that would add a default, a preset or enforcement code needs the
  user's explicit OK first.
- Be concise: the user often reads on a phone. Ask questions in plain text.
- Commit and push as work lands. Merging to main needs the user's OK.
- Before reporting a change done, check it against the docs; update the docs or
  say what doesn't match. Launcher changes land only with
  `runtime/test_launcher.py` passing, plus a new test for any new rule.
