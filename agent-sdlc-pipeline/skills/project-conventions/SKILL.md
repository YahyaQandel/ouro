---
name: project-conventions
description: Use when changing this project's own code - adding a table, a domain function, an API route, or running its test suite. Covers the traps that cost real debugging time and the checks that catch them before review does.
---

# Developing This Project

This project's own `CLAUDE.md` is the authority on its conventions — read it
from a current checkout and follow it. This skill covers what a project's
CLAUDE.md typically does *not* say: machine-specific caveats, guards that
only fire if you run them, and failures that surface hours later or not at
all. It is a checklist of question categories to fill in per project, not
a specific project's own answers — read `CLAUDE.md` and this project's own
test suite/scripts to get the real values for each section below.

**Scope.** Changing this project's code. For running the app, signing in
and screenshots use **run-project**. For filing the ticket and the
definition of done use **task-checklist**.

## Before the first edit

**Read `CLAUDE.md` from a current checkout, not a stale one.** A long-lived
local checkout can drift hundreds of commits behind the remote's main
branch; following a stale `CLAUDE.md` produces confident, wrong work.

```bash
git fetch origin
git rev-list --count HEAD..origin/<main-branch>   # 0 is what you want
```

**If this project uses worktrees for isolated feature work, give every
worktree its own dependency environment — never share one by symlink.**
An editable/dev install commonly writes **one** absolute path into its
package metadata, so a shared virtualenv (or equivalent per-language
dependency environment) resolves imports to whichever worktree last ran
its install step — a suite can pass while proving nothing about the code
you're actually editing. Check this project's CLAUDE.md or setup scripts
for its own worktree-creation command (e.g. a `new-worktree.sh` helper)
and its own per-worktree install command (e.g. `uv sync`, `npm install`,
`bundle install`), and always run the install step freshly in a new
worktree rather than copying or symlinking an existing one. This is
typically cheap — isolated dependency environments install in seconds and
cost megabytes, not gigabytes, because most package managers hardlink or
cache — so there is rarely anything to save by sharing.

## Running tests

Read `[project.stack].test_command` from `pipeline.toml`, or this
project's own CLAUDE.md, for the actual command and flags. Generic
cautions that apply regardless of the specific command:

**A red suite is not automatically a red branch.** Before reporting any
failure, re-run it alone. A test that passes in isolation, in a module your
branch never touched, is environment — a starved box, a wedged database, a
resource limit — not a defect. Reporting it as one sends someone chasing
nothing. Concurrency and connection-pool tests are the usual casualties.

**If tests run in parallel, check whether that's actually safe for this
project** (e.g. does each parallel worker get its own isolated database or
state, or do they share one?) before assuming a parallel flag is free —
some projects' parallel test runners can cause resource exhaustion
(e.g. out-of-memory) when over-provisioned, which then misreads as real
test failures in unrelated modules.

**Killing a stray test run: match on the process name, never on the full
command-line pattern via something like `pkill -f <test-runner>`.** That
pattern also matches the command line of the shell invoking it, so it can
kill your own process. Match on the actual process name/comm field instead.

## Adding a table (if this project uses a relational database)

**Run the whole test suite immediately, before writing any code against a
new table.** Check whether this project has a guard test that verifies
cascade/cleanup behavior (e.g. "does deleting a parent record correctly
clean up every table that references it") — if one exists, a new table is
exactly the kind of change that can silently break it. If no such guard
exists yet, consider whether this project needs one for the schema you're
adding.

Any such guard typically only walks tables it knows to check — new foreign
keys to other core tables may have no equivalent guard, so check those
deletion paths by hand. Order matters when tables reference each other —
children before parents.

## Domain / data-access functions

Find this project's own existing pattern for domain or data-access
modules (not route handlers) and follow it — a consistent shape for module
docstrings, exception classes, and function argument order.

**Validate everything before the first write/mutation.** A guard placed
after a destructive statement still raises, but still leaves the
destructive half done. The test that proves you got this right is not the
one asserting the exception — it is the one asserting *prior state
survived the rejected call*.

**Unique-collision / constraint-violation handling depends on the
statement type.** Learn this project's established pattern for insert vs.
update conflict handling (it's often asymmetric — an insert and an update
against the same unique constraint are often handled differently, and both
can be correct in their own context). Never roll back or abort a shared
transaction from inside a function another function calls mid-transaction
— it discards the caller's uncommitted work.

**Any audit/logging column that attributes an action to an owning
entity (e.g. an organization, a tenant) is easy to get silently wrong.**
If this project has multi-tenant or multi-org audit logging, learn its
rule for when that attribution column is set vs. deliberately left null
(e.g. "object belongs to exactly one tenant" vs. "object is globally
shared, so there's no single correct owner") — a wrong value here
typically fails silently: nothing throws, but the people who should see
the action never do, because list/filter queries rely on it being correct.

## API routes

Find this project's own best existing example of a route and copy its
shape exactly — auth/scope checks, how it resolves a child resource's
access by way of its parent, response status codes, logging (don't double
it if a called domain function already logs).

**Anything a client can send must map to a handled status.** A body
referencing another resource by id — or an explicit `null` for an optional
field that survives partial-update deserialization — can reach the
database as a raw constraint violation and surface as a 500 if the domain
layer doesn't validate it first. Validate in the domain function so every
caller is covered, not just the route.

If this project tags/groups its API routes for documentation (e.g. OpenAPI
tags), confirm a new tag is actually included wherever that grouping is
filtered — an untracked tag can make routes vanish from generated docs
with no error.

## Tests that cannot fail

Watch for these shapes, which look like coverage but assert nothing real:
- A count or size assertion satisfied only by its degenerate case (e.g.
  passes against a hardcoded `0`).
- An error-code assertion satisfied by the framework's own generic
  validation error, rather than by the specific domain exception it's
  meant to test.
- A "this didn't cascade" assertion that's actually confounded by a
  *second*, unrelated constraint blocking the same operation.

**Prove the test can fail.** Break the implementation or the schema,
watch that specific test go red, restore it. A regression test nobody has
seen fail is a guess. Confirm the working tree is clean afterwards — a
stray schema mutation left behind is worse than the bug.

## Filing tickets

See the **task-checklist** skill and `[project.tickets]` /
`[project.checklist]` in `pipeline.toml` for this project's actual ticket
system, workflow, and Definition-of-Done conventions — they vary enough
between projects (ticket types, required fields, transition names, whether
user-facing and implementation work are tracked as separate linked items)
that there's no useful generic template to give here beyond: write
user-facing tickets in terms of the person and the outcome, not the
mechanism, and keep acceptance criteria observable without reading code.

## Common mistakes

| Mistake | Consequence |
|---|---|
| Sharing a dependency environment across worktrees | imports resolve to whichever tree last ran install; a suite passes while proving nothing |
| Reading CLAUDE.md from a stale checkout | you "correct" guidance that was already right, confidently |
| Assuming a parallel test flag is free | can cause resource exhaustion in unrelated modules, which reads as real failures |
| Killing processes by matching the full command line | can kill your own shell — the pattern matches its own invocation |
| Reporting a red suite without re-running the failure alone | someone chases an environment artifact |
| Adding a table without running the full suite | a cascade/cleanup guard (if one exists) would have caught it in one run |
| An API route tag not registered wherever tags are filtered | routes vanish from generated docs with no error |
| Audit-log attribution left wrong on a scoped/owned target | the people who should see an action never do; no test fails |
| Validating after a destructive statement | a rejected call still destroys data |
| Trusting a green test you have never seen fail | it may assert nothing |
| Changing a documented guarantee without checking user-facing docs | docs now promise users something false |
