---
name: task-checklist
description: Use at the START and END of any work item - a feature, a bug fix, a UI change. Covers filing the ticket before starting, and the release notes / help / API reference updates that make the work complete. Invoke it when asked to build, fix, or change anything in this project, not only when asked about process.
---

# Definition of done for a change

Work is not finished when the code passes. It is finished when someone who
did not do it can find out that it happened, and a user can find out how to
use it.

This is a checklist of question categories, not a specific project's
answers — read `[project.tickets]` / `[project.checklist]` in
`pipeline.toml` and this project's own CLAUDE.md for the real ticket
system, workflow states, and DoD items. Four things, roughly in this
order. The first happens before you write code.

## 1. File a ticket — before starting

**Every change gets one**, including a one-line CSS fix, unless this
project's own conventions say otherwise. A commit with no ticket is
invisible to anyone reading the tracker.

**The usual exception is standalone prose** — a correction with nothing to
estimate, schedule, or review. The test: would anyone ever search the
tracker for it? A change to infrastructure, settings, or a host config is
the case people most often get wrong here — it looks like "not a code
change, so no ticket", but a settings change often leaves no diff for
anyone to find later, so the ticket *is* the only record.

### Search for an existing ticket before filing — it often already exists

A tracker holds requests filed by people who are not you. Filing a second
ticket for the same thing splits the discussion and hides that someone
already asked. Before creating anything, search by keyword **and** by any
epic/parent grouping the project uses, using the user's likely vocabulary,
not your implementation's — a request to "add versioning" may be filed by
someone else as "UI: show build number".

What to do with what you find:
- **An existing parent/epic covering the work** — file as its child if the
  ticket system supports a real parent-child link at creation (some
  systems can't reparent after the fact via API — get it right at
  creation if so, otherwise use whatever weaker "relates to" link exists).
- **An existing open ticket for exactly this** — work that one; don't file
  a twin.
- **A closed ticket for exactly this** — read it first. It usually says
  why the obvious approach wasn't taken.

Learn this project's own conventions for: which project/queue new tickets
go in, who gets assigned by default, what "fix version" or equivalent
field is expected, and what status a new ticket starts in vs. what status
means "ready for the reporter to verify" vs. "done." Ask once if
`pipeline.toml` / CLAUDE.md doesn't say, rather than guessing from another
project's conventions.

**Don't hardcode an assignee id or any other account-specific id.** If the
ticket API exposes a "who am I" endpoint, use that to resolve the current
token's identity rather than hardcoding one you saw once.

### A review/handoff status usually means reassigning too, not just moving the status

If this project's workflow has a "ready for review" or "in review" status,
check whether the convention is to also reassign the ticket back to its
reporter at that point — leaving it assigned to whoever did the work can
make the board read as "still being worked" when it's actually waiting on
someone else, and that someone has no signal anything is waiting for them.
If so, that transition is two API calls, not one: reassign, then
transition the status.

**If the ticket's reporter is a machine/agent account, check this
project's convention for who such tickets should be reassigned to
instead** — a non-human reporter usually can't verify anything, so
reassigning review back to the same bot parks the ticket where no one
looks. Don't guess an identity from a display name; resolve it properly
against whatever user-lookup the ticket API provides.

Conventions that are easy to get wrong regardless of project:
- **A bug title states the problem, never the solution** — it's what
  someone searches for when they hit the same thing again.
- **Always include a reproducer.** Exact steps, or a URL and what to look
  at. A bug report you can't re-trigger is a note, not a ticket.
- **A task states the work, not the deficiency** — bugs describe what's
  broken (so a search finds it later); tasks describe what gets built (so
  it can be estimated and reviewed). A missing capability is a task, not a
  bug. Give a task acceptance criteria: what must be true when finished.

### Where the ticket system actually lives

Check whether this project's ticket system is only reachable on a
specific instance (e.g. only in production, not in a local dev database)
— ask once if unclear rather than assuming the dev environment has it.
Filing then needs either the system's own web UI (signed in however this
project authenticates) or an API token, following whatever request shape
that system's API actually documents — verify field names and required
fields against its real schema rather than assuming they match another
ticket system you've used before (issue-type ids, "fix version" ids, and
description formatting flags are the most common places assumptions turn
out wrong).

If no token or access is available, say so and ask — don't skip the
ticket silently.

## Claiming work, when more than one agent/session might be working the queue

If this project supports multiple agent sessions pulling from the same
queue, learn its actual queue definition (e.g. "a specific status, 
unassigned, without an opt-out label") — don't assume one.

**Claiming is a race if the read-then-write isn't atomic**, and a
same-minute double-claim is a real failure mode, not a theoretical one:
two sessions can both see an unassigned ticket and both assign it, with
one silently winning the field while the other is already writing code.
The generically safe pattern:

1. Add a small random delay before acting, so concurrent pollers don't
   run in lockstep.
2. Re-read the ticket and confirm it's still unclaimed.
3. Assign it to yourself.
4. **Re-read it again and confirm the assignment actually stuck as you.**
   If it didn't, you lost the race — take nothing, say nothing on the
   ticket, move on.

Only after that confirmation move it to an in-progress status and start
work. A claim that skips the re-confirmation is how two sessions end up
shipping the same fix twice.

**One claimer per session, even if the session runs several agents at
once.** The confirmation step above only proves you beat a *different*
token/identity — it can't distinguish you from another agent sharing your
own session's credentials. If a session runs parallel subagents, only the
one actually driving the ticket workflow should touch the ticket API.

**If a ticket turns out not to be suited for an agent** — it needs a
product decision, access you don't have, or human judgment — hand it
back in an order that doesn't create a race window: add any "needs a
human" label *before* unassigning and moving it back to the queue, not
after. Leave a comment saying what a person needs to decide.

### Moving the ticket through its workflow

Learn this project's real transition names — don't assume "In Progress" /
"In Review" / "Done" are literally what it calls them, and don't assume a
transition API takes a status name vs. a status id without checking.
Move the ticket through intermediate statuses as the work actually
progresses, rather than jumping straight to "done" at the end — the board
should reflect what's actually happening now.

**Learn this project's actual deploy/branch model before assuming
anything about it**: which branch is production, whether staging
auto-deploys on merge to some branch, who is allowed to open or merge a
release PR, and what merge strategy that branch requires (a squash or
rebase can strand commits and cause painful divergence on some branching
models — check rather than assume). Many projects reserve opening/merging
a release-bound PR for a specific human; if so, an agent's work ends at
"feature PR open, CI green, ticket named" — not at merging anything
upstream of that.

If you ever do write to an existing PR's title/body via an API or CLI
tool, **read it back afterward to confirm the write actually took** — at
least one common tool (`gh pr edit`) is known to fail silently against
certain GitHub configurations (projects-classic-related deprecations),
printing a warning and changing nothing.

There is often **no CLI verb for creating a ticket directly in the
tracker's own database** — don't write the row via direct SQL even if you
have database access: it typically skips workflow defaults, creates no
history, and can desynchronize an id/counter the application relies on,
causing the next real ticket to collide.

## 2. Release notes

Check whether this project uses a **fragment-based changelog** (one file
per change, e.g. `changelog.d/<ticket>-<slug>.md`, assembled into a
shared changelog at release time) rather than direct edits to a shared
changelog file. The fragment pattern exists specifically to avoid the
failure mode of multiple in-flight branches all editing the same shared
file and conflicting with each other — if this project has shared
changelog files AND frequent parallel work, and does *not* yet have a
fragment convention, that combination is worth flagging as a problem to
fix, not just a style preference.

If a fragment convention exists, it typically separates:
- **A developer-facing entry**: root cause of a fix, not just the
  symptom, naming the files/functions touched.
- **A user-facing entry**: what changed for the user, with no
  implementation detail — and an explicit "none" sentinel when the
  change has no user-visible effect, so a missing section reads as an
  error rather than an ambiguous omission.

Check this project's own README/convention doc for the exact format,
required sections, and whether a user-facing entry should cite a specific
ticket (and if so, whether that's the immediate ticket or a parent
epic/theme — projects vary on this).

## 3. User-facing docs — when behaviour a user can see has changed

If this project serves end-user help documentation, update it for any
user-visible behavior change. Write for the person doing the task, not the
person who built it — say what an action *means for their work*, and
leave the mechanism to the changelog and code comments.

While editing, **check the surrounding content is still accurate** — don't
just add a new paragraph next to ones nobody has re-verified in a while.
Stale adjacent claims are a real, recurring failure mode in long-lived
help docs.

## 4. API reference — when endpoints change

If this project auto-generates API documentation from route code (e.g. an
OpenAPI/Swagger schema), check whether a new route needs any manual
registration to actually appear in it (a tag, an explicit inclusion list)
— many frameworks only surface routes that are registered or tagged a
particular way, and a route that type-checks and runs can still be
invisible in generated docs if that step is missed. Verify by fetching
the live schema after your change, not by reading the route code and
assuming it is picked up.

Keep hand-written prose (auth model, any non-obvious request/response
conventions) in one place that links to the generated schema, rather than
hand-maintaining a second endpoint list that can drift from the real one.

## Order of operations

```
claim a ticket     ->  ticket to in-progress
                   ->  code + tests  ->  changelog entry (if applicable)
                   ->  user-facing docs (if user-visible)
                   ->  check generated API docs (if routes changed)
                   ->  feature PR open, CI green
                   ->  hand off the PR number / ticket    <- your work often ends here
                   ->  (reviewer/approver merges it per this project's
                        own branch and deploy model)
                   ->  ticket to its review/handoff status
                   ->  claim the next ticket
                        ...
                   ->  (later, once approved/merged/verified) ticket to done
```

The ticket is opened first and closed last. Everything in between is a
single change, and a commit that adds a feature without its changelog
entry (if this project expects one) is an unfinished one.

**A review/handoff status is usually a handoff, not a wait.** If this
project's workflow has one agents routinely reach (e.g. "in review"),
check whether the convention is: once the PR is open, that ticket's work
is done — don't sit on approval, go claim the next ticket instead, and
let the actual "done" transition happen later, often in a different
session.

**Finish one before starting the next.** "Finished" typically means a PR
is open, not that it was approved. Carrying an unfinished ticket's
assumptions into another one is how scope bleeds between unrelated
changes.
