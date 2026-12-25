# AGENTS.md

OpenCode reads this file directly; Claude Code loads it through the root `CLAUDE.md`.
Both inherit global collaboration and safety instructions.
This file defines Habit130/kev boundaries, workflow, review rules, and context routes.
Repository workflow overrides inherited skill examples. Technical detail is loaded on demand.

## Repository boundary

- This public fork supports habit's personal Kev use and small experiments.
  Start with local inference on public small checkpoints and the System One API.
- One repository owns `kev/`, `scripts/`, `modal_app.py`, `tests/`, `playground/`,
  `space/`, and `tools/review/`. Use one root `CONTEXT.md`.
- Preserve upstream attribution, release evidence, model cards, and frozen suite bytes.
  New data needs a new version and manifest. Never commit weights or private records.
- `jaredpalmer/kev`, its Hub repositories, Space, private data builders, and cloud
  resources are upstream-owned references, not writable resources granted to this fork.
- Model downloads, training, paid calls, deployment, publication, resource deletion,
  and access outside this workspace need explicit task-specific authorization.
- `PLAN.md` records inherited research history and methods, not habit's current budget
  or permission. Published skill examples do not override this boundary.
- Follow `playground/AGENTS.md` before playground work. Machine instances belong in
  ignored `.local/agent-context.md`; no credentials belong in governance artifacts.

## Roles

- habit owns goals, scope decisions, and authorization, approves pull requests as
  `Habit130`, and alone squash-merges.
- Agents work as `Habit098`: one branch/worktree, one PR, and one active writer per
  change. Implement, verify, and report each claimed result with its evidence and Pass/Fail.
- Use a GitHub issue when habit asks for one or the work spans several PRs; a PR that
  resolves an issue says `Closes #<issue>`.

## agov

- Run the trusted shared `agov inspect --json` at the registered root. Check
  `tool`, the delegation, checks and existing goals. Keep registration, policy
  and history outside Git. Stop and consult habit on identity or policy drift.
  Registration, version changes and protection settings remain habit's decisions.
- Resume the existing goal with `inspect --goal <id>`. For an explicit new
  request within `kev/` or `tests/`, start from a clean baseline with
  `agov start --intent "<request>" --scope <path>`. Check paths with
  `agov inspect --path <file> --json`. Return sensitive or out-of-scope
  changes to habit. The local delegation permits business work and verification within
  that scope. It cannot submit a PR, merge, run a paid job or authorize
  access to private inputs.
- During development, target the affected behavior first. For example, use
  `uv run --extra serve python -m pytest tests/test_research.py -k contrastive_pairs`
  for pair generation in an authorized environment. Broaden for shared inputs
  or unclear impact. Keep the applicable [delivery checks](docs/agents/build.md)
  and parity evidence. Report their results separately from the registered
  offline check, which covers only one invariant of generated pairs.
- After committing, check scope with `agov inspect`. For an authorized PR,
  `agov deliver --pr <number> --json` handles review and the registered check.
  Use `agov verify --json` only when early feedback is useful. On
  `review_required`, give only the packet and read-only repository access to
  an independent reviewer without the implementation conversation. Follow
  the packet and cover the full change. Avoid repeating checks or dispatching a
  request already under review. Verify the source and request digest and
  submit original replies from outside the repo with `--feedback <file>`.
  Never self-review. Only Habit130 approves and squash-merges. After merge,
  verify the landing. Technical acceptance requires `accepted` with
  `receipt.current` true and `receipt.head` matching the landed commit.

## Git remotes and workflow

- `origin` = `https://github.com/Habit130/kev.git`, the write remote and PR target.
  The existing default branch is `main`; local `main` tracks `origin/main`.
- Start each independent `<type>/<kebab-slug>` branch from the latest `origin/main`.
  Do not use stacked PRs. Parallel work uses separate worktrees.
- Use English Conventional Commits and English PR text with Motivation, Changes,
  and Verification.
- Agents may branch, commit, push feature branches, and create/update PRs.
  Never merge, enable auto-merge, force-push, write directly to `main`, or change
  branch protection or rulesets.
- habit squash-merges. Merged remote branches are deleted automatically.
  Verify the delivery on `origin/main` before safe local cleanup.
- GitHub protects `main` with two active rulesets and no bypass actors. `main`: PR-only,
  squash-only, no force-push or deletion. `agov main`: one approval, stale approvals
  dismissed on push, and strict required checks `python` and `playground` from GitHub
  Actions. Classic branch protection is off. Report observed CI and review state.
- No Codex review is requested.

## Code Review Rules

- Report a blocking finding only for a concrete P0/P1 introduced on a supported path.
  State trigger, impact, primary evidence, and safe path or exception.
  Style, optional refactors, and stronger-than-requested tests are non-blocking.
- P0: catastrophic, system-wide or broadly irreversible impact, such as widespread
  unrecoverable data loss, a credential exposure enabling unauthorized access, or loss of
  the primary product, with no containment before merge. P1: a concrete defect on a
  supported path that breaks a core operation, corrupts canonical or persisted data, or
  violates an established security or privacy boundary, with no acceptable workaround.
  P2/P3 findings are non-blocking follow-up.
- Flag consequential violations of question isolation or input integrity: sibling
  question leakage, forged delimiters, or silently dropped state content.
  Use `kev.model.encode`, `user_tokens`, and `admit`; an explicit truncation opt-in
  must report truncation. Verify affected paths with existing isolation/parity tests.
- Flag consequential data/privacy violations: private text or family-list disclosure,
  in-place frozen-data edits, or training/evaluation contamination.
  Use new suite versions, hash-pinned manifests, private mirrors, `validate_training`,
  and `pool_conflicts`. Historical reproduction must stay labelled as historical;
  it does not authorize a new contaminated fit or training on eval-only sources.

## Agent skills

Load only the rows triggered by the task.

| Task | Required context |
| --- | --- |
| Issue operations | `docs/agents/issue-tracker.md` |
| Triage and labels | `docs/agents/triage-labels.md` |
| Setup, build, tests, packaging, CI | `docs/agents/build.md` |
| Terms, ownership, architectural decisions | `docs/agents/domain.md`, `CONTEXT.md`, `docs/adr/` |
| Model, serving, training, data, calibration, or module changes | `docs/agents/kev-reference.md`, `.agents/skills/kev-verify/SKILL.md` |
| Registered research or Modal work | `docs/autoresearch.md`, `.agents/skills/kev-modal-study/SKILL.md` |
| Structural review | `.agents/skills/thermonuclear-code-review/SKILL.md` |
| PR writing | `.agents/skills/kev-pr-description/SKILL.md` |
| Earlier research history | `PLAN.md`; `.agents/skills/kev-knowledge/SKILL.md` only after access authorization |
| Published deploy/fine-tune workflows | `skills/kev-deploy/SKILL.md` or `skills/kev-finetune/SKILL.md`, within this fork's boundaries |

## Shared-state gate

- Parallel work uses a separate worktree per issue and one active writer per PR.
- Before starting a change, allocate exclusive ownership of each applicable GPU/Metal workload,
  model-server process, listening port, mutable environment, and output directory.
- Cloud work also allocates the confirmed account/app, study/run names, mutable volume
  paths, watcher/pull ownership, and spend budget. Existing leases remain mandatory.
- Record allocations on the issue or PR; store machine instances in `.local`.
  An unallocated or already-owned resource blocks its use, not unrelated work.
