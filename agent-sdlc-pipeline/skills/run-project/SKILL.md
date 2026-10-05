---
name: run-project
description: Use when you need to actually run this project - start the local server, sign in, drive a page, check dark mode, take a screenshot, or run the test suite. Covers the environment details that are not discoverable from the repo alone.
---

# Running This Project Locally

This is a checklist of question categories, not a specific project's
answers. Read `[project.stack]` in `pipeline.toml` and this project's own
CLAUDE.md / setup docs for the real commands, then prefer those over
improvising — the details that bite are the ones that look incidental.

## Interpreter / runtime

Confirm which interpreter or runtime belongs to the tree you're working in
(e.g. a per-worktree virtualenv, a per-worktree `node_modules`) rather than
assuming a global one. If this project gives every worktree its own
isolated dependency environment (see the `project-conventions` skill), use
that worktree's own copy — never a symlinked or shared one, since a shared
environment can resolve imports to whichever worktree last ran its install
step, making a green suite prove nothing about the code you're editing.

## Databases (if this project uses one)

Check whether the project uses **separate databases for local dev vs.
tests**, and whether the test database is further separated per-worktree
to let multiple sessions run tests concurrently without colliding. Never
point a test run at the dev database that holds real/imported data — two
test processes against the same database can drop the schema under each
other, which looks exactly like a flaky test rather than a configuration
mistake.

## Start the server

Use `[project.stack].run_command` from `pipeline.toml`, or this project's
own documented start command. If startup needs environment variables
(a database URL, a session secret, a dev-login flag), get those from
`pipeline.toml` or this project's own setup docs — ask the user once if
neither documents them, rather than guessing.

**Pick a port nobody is using, and kill any stale server from an earlier
session before starting a new one on a different port** — otherwise an old
server from before your last code change keeps answering requests, and you
can end up screenshotting or testing against a change you didn't make.

## Sign in and drive it

If this project has a dev-only authentication bypass (common in local
dev environments to skip a real SSO/OAuth flow), find it in the project's
own docs — don't assume a specific path. Use a cookie jar with `curl` to
maintain a session across requests.

**If POST requests need a CSRF token**, learn which page(s) actually serve
one in their HTML (some pages — e.g. an API-only or SPA-served route — may
not carry the token at all, which silently produces a confusing 403 with
no indication of why). Confirm you're scraping the token from a page that
actually has it before assuming the whole CSRF mechanism is broken.

## Checking dark mode / theming (if this project has a theme system)

**Look at an actual rendered screenshot — do not reason about correctness
from the stylesheet alone.** Checking that CSS classes exist in a template
is not the same as confirming the rendered result looks right: elements
with no class at all (an unstyled native `<input>`, `<select>`, or
`<button>`) can render in a broken, unreadable combination (e.g.
white-on-black) that only a visual check catches.

If the theme is a per-user, database-backed preference rather than a
client-side toggle, you may need to set it directly for your test/dev user
before fetching the page, then restore it afterward.

## Screenshots

**Check whether your browser automation tool can write to your working
directory at all** — a sandboxed browser install (e.g. installed via snap
or a similar confinement mechanism) can refuse to write a screenshot
outside specific allowed directories, failing with a confusing "no such
file" error even though the target directory visibly exists. If so, write
to an allowed location (commonly somewhere under `$HOME`) instead.

**If the captured page references assets via root-relative paths** (e.g.
`/static/...`) and you're rendering it from a local file rather than
fetching it live, those asset URLs need to be rewritten to absolute URLs
first, or the page renders completely unstyled — which is easy to misread
as a real CSS bug.

Always **Read the resulting image file** — a screenshot you never actually
looked at proves nothing about whether the UI is correct.

## Tests

Use `[project.stack].test_command` from `pipeline.toml`. If the full suite
takes long enough to exceed a typical foreground command timeout, run it
in the background and poll a log file for completion rather than blocking
on it synchronously. Prefer running a single targeted test file while
iterating — much faster feedback than the full suite.

## Deploying what you ran

If this project deploys via a CI/CD pipeline (e.g. a GitHub Actions
workflow) rather than by hand, use that pipeline — check this project's
own docs for the exact trigger command. Before dispatching a deploy right
after pushing, confirm the commit's own checks have actually finished
(not just that none have failed yet) — a deploy gate that reads
"no check has failed" can still refuse a dispatch made while checks are
still in flight, which reads as a confusing rejection rather than "wait
longer."

Afterwards, verify the deploy actually landed rather than trusting a green
checkmark alone — and if any pages require authentication, remember that
an unauthenticated request to a login-gated page typically redirects
rather than erroring, so a raw `curl | grep` for expected content can
silently be reading a redirect page instead of the real one.

## Finishing the work

Running it is not the end. See the **task-checklist** skill and
`[project.checklist].dod_items` in `pipeline.toml` for what a change needs
before it counts as done (e.g. a ticket, changelog entries, user-facing
docs, API docs) for this specific project.

## Teardown

Kill any server process you started, and clean up any temp files (e.g.
screenshots) you wrote outside the repo. If you wrote test/probe data into
a database that holds real data (not an ephemeral test database), undo it
— a probe row left behind in a real dataset is clutter, not test residue.

## Things that look broken and are not

- A redirect status code on an unauthenticated request to a login-gated
  page is often success, not failure — check what the project considers
  normal before treating it as broken.
- `pkill -f <pattern>` can kill your own shell if the pattern matches the
  command line of the process running it (e.g. a wrapper shell). Match on
  something more specific — a port, a distinct process name — instead.
- A `curl ... | grep` for page content finding nothing can mean "you're
  not signed in and got redirected to login," not "the content is
  missing." Use a cookie jar, or check the rendered output directly.
