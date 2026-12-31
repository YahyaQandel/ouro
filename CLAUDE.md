# Developing on ouro

These rules apply to every change in this repo.

## Authorship

- Commits and PRs carry my name only. Do not add `Co-Authored-By` trailers, "Generated with" footers, or any mention of an AI assistant or model.

## Issues and status

- Every change starts as a GitHub issue. No issue, no work.
- Status is tracked with labels:
  - starting work: add `status: in progress`
  - PR opened: swap it for `status: in review`, and link the PR with `Closes #<n>`
  - PR merged: `gh issue close <n>` if GitHub did not close it already, and drop the status label
- Branches are named `GH-<n>-<short-slug>`.

## Worktrees

- Every change gets its own worktree. Never edit on `main` in the main checkout.
- `git worktree add .claude/worktrees/GH-<n>-<slug> -b GH-<n>-<slug> origin/main`

## Tests

- TDD: write the failing test first, watch it fail, then make it pass.
- Every change ships with a test, docs and agent prompts included (see `ouro/agent-pipeline/tests/test_docs.py`).
- Web interface (`ouro/agent-pipeline/web`) changes need E2E tests written as Gherkin `.feature` files under `ouro/agent-pipeline/e2e/features/`, one folder per feature. The scenarios describe behaviour in product language, so the features folder doubles as the product documentation.
- E2E tests follow the rules in `ouro/agents/automation-tester.md`: Playwright, Page Object Model, `data-testid` selectors (stable `id` when there is none), no assertions in page objects, no `waitForTimeout()`, independent tests.

## Before opening a PR

- Run the full unit suite (`test_command` in `pipeline.toml`) and, when the web interface changed, the E2E suite. Both must pass locally. Do not open a PR on red tests.

## Commits and PR descriptions

- Short and to the point: a subject line, and a body only when the why is not obvious.
- Run the humanizer skill (`humanizer:humanizer`) over every commit message and PR description before using it.
- Reference the issue: `GH-<n>: <subject>` for commits, `Closes #<n>` in the PR body.
