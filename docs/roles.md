# Roles

A role is a contract, not a persona. Persona text carries no weight (research
report 1). Role declarations are written by agents and kept in the role library, except
the seeds, which the user owns.

## Role declaration

```yaml
owner: <user (seeds only) or librarian>
role: <name>
purpose: <one sentence>
isolated: true                        # optional: no status/ mount (an independent vote)
reads: [<artifact kinds or paths>]
writes: [<artifact kinds or paths>]   # enforced by mounts, not by trust
tools: [<tool or MCP server names>]   # `start a session`, or `run a job` (jobs only)
process: [<the steps it follows>]
done_when: <the artifact it must produce>
must_not: [<things outside its contract>]
version: <n>
lineage: <previous version and the trial that adopted this one>
```

A role names no model. The model is chosen when a ticket is staffed.

## The seed

The user owns the seeds in `roles/`, recopied into `library/seed/` at every
launcher start:
- **intake**: reads the idea and limits, gets the ledger approved, starts the lead;
- **ledger-reviewer**: checks the draft ledger before the user sees it;
- **panelist**: one isolated vote on open ledger choices;
- **main-builder**: owns the product across rounds (`continue_from`); may run
  jobs, not start sessions;
- **solo-builder**: builds the whole ledger alone, as a baseline for the team;
- **merger**: the only role that can move main;
- **steward**: woken by the launcher, decides whether a run is stalled and what
  it does next;
- **advisor**: a read-only copy of a finished session's conversation, opened by
  `consult`, answering a question (`advice`);
- **releaser**: names the repos for the accepted product; the launcher pushes;
- **librarian**: trials role and practice proposals, and lessons from a newer `learned/` snapshot;
- **auditor**: attacks the enforcement rules.

Also there: `process.md` (the floor: the steps every run must have),
`facts.md` (model facts), and `artifacts.md` (the documents agents hand each other).
Every other role, including lead, QA, builder, evaluator and acceptance, is
drafted by agents and adopted through the trial process below. Changes to the
seeds need the user's approval.

## Independence rules

These are about who may judge what, so they hold for every role an agent writes:
- A role that builds something never writes the tests, criteria or verdicts for it.
- QA reads criteria and the design, never the implementation; its tests run
  against a build through a job (`tests: artifacts/tests`).
- A verdict rests on what ran: its own commands, or a job on the exact commit.
- The acceptance agent did not build any of the work it accepts.
- A reviewer works in a separate session from the author.

## Adopting a role into the library

1. An agent files a `role-proposal` (the retrospective does this each run).
2. The librarian, a different agent, picks a held-out task the author didn't
   choose, with checks the author can't see, and trials the proposed role and
   the current library version (if any) on that same task, on the same model. It
   judges from what ran (outputs, verdicts, costs), not the proposal's claims.
3. If it holds, the librarian writes it to `library/roles/` as a new version
   (`owner: librarian`); the previous one moves to `library/roles/history/` for rollback.

Practice (`library/process/practice.md`) changes the same way: a
`process-proposal` names the change and the records behind it; the librarian
adopts it as the next version, marked on trial (the old one to
`library/process/history/`); a later librarian, once enough runs used it, keeps
it or restores the previous version from the records.

Roles used only within one run need no trial; they are recorded with the run.
