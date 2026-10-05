#!/usr/bin/env bash
# Follow a pipeline run as its artifacts are written.
#
# Watches every *.md under .scratch/<slug>/ -- the handoff artifacts
# (spec.md, dev-report.md, arch-review.md, test-report.md,
# automation-report.md), pipeline-status.md, bugs/, and agent-logs/.
#
# It deliberately does NOT watch agent-logs/ alone. That directory used to
# stay empty for a whole run -- the orchestrator was told to create it in
# Step 0 but no step ever wrote to it and no gate checked it, which looked
# exactly like a broken watcher. Each dispatching step now has an explicit
# "Agent log" instruction and each transition gate checks for the file, so
# logs do land; but the artifacts named by each step's "Handoff" line are
# still the better progress signal, because there is exactly one per step
# and it is what the next agent consumes.
#
# Artifacts are written whole (Write), not appended to, so this polls mtime
# and prints what changed rather than using `tail -f` on one file: tail -f
# holds a file descriptor and would go silent the moment an agent rewrites
# the file underneath it.
#
# Usage:
#   ./scripts/pipeline-watch.sh                    # auto-detect newest run
#   ./scripts/pipeline-watch.sh <feature-slug>     # specific run
#   ./scripts/pipeline-watch.sh --clean            # wait for NEW run only
#
# Env:
#   WATCH_MAX_LINES   lines to show for a new/rewritten file (default 60)
#   WATCH_INTERVAL    poll seconds (default 2)

set -uo pipefail

BIN="$(cd "$(dirname "$0")" && pwd)"
# Project paths come from the project's pipeline.toml via the shared config
# resolver, so this script carries no project-specific paths of its own.
SCRATCH="$("$BIN/pipeline" config --get run_dir)"

MAX_LINES="${WATCH_MAX_LINES:-60}"
INTERVAL="${WATCH_INTERVAL:-2}"

BOLD='\033[1m'
DIM='\033[2m'
CYAN='\033[36m'
YELLOW='\033[33m'
GREEN='\033[32m'
RESET='\033[0m'

CLEAN_MODE=false
slug=""
if [ "${1:-}" = "--clean" ]; then
    CLEAN_MODE=true
else
    slug="${1:-}"
fi

# Snapshot existing .scratch/ dirs at startup so --clean can ignore them
EXISTING_SLUGS=""
if $CLEAN_MODE && [ -d "$SCRATCH" ]; then
    EXISTING_SLUGS=$(ls -d "$SCRATCH"/*/ 2>/dev/null | xargs -I{} basename {} 2>/dev/null | sort)
fi

find_new_slug() {
    # In clean mode, only return a directory that didn't exist at startup
    if $CLEAN_MODE; then
        for dir in $(ls -td "$SCRATCH"/*/ 2>/dev/null); do
            local candidate
            candidate=$(basename "$dir" 2>/dev/null)
            if ! echo "$EXISTING_SLUGS" | grep -qx "$candidate" 2>/dev/null; then
                echo "$candidate"
                return
            fi
        done
        echo ""
    else
        ls -td "$SCRATCH"/*/ 2>/dev/null | head -1 | xargs basename 2>/dev/null || echo ""
    fi
}

if [ -z "$slug" ]; then
    slug=$(find_new_slug)
fi

if [ -z "$slug" ] || [ ! -d "$SCRATCH/$slug" ]; then
    if $CLEAN_MODE; then
        echo -e "${GREEN}Clean start — waiting for new pipeline run...${RESET}"
    else
        echo -e "${YELLOW}No active pipeline run found. Waiting...${RESET}"
    fi
    # Wait for a .scratch directory to appear
    while [ -z "$slug" ] || [ ! -d "$SCRATCH/$slug" ]; do
        sleep "$INTERVAL"
        slug=$(find_new_slug)
    done
fi

run_dir="$SCRATCH/$slug"

echo -e "${BOLD}${CYAN}Pipeline watcher — $slug${RESET}"
echo -e "${DIM}Watching $run_dir/**/*.md${RESET}"
echo ""

# Most recently modified .md in the run dir, one level down included
# (agent-logs/, bugs/). Emits "<mtime> <path>".
latest_md() {
    find "$run_dir" -maxdepth 2 -type f -name '*.md' -exec stat -f '%m %N' {} + 2>/dev/null \
        | sort -rn | head -1
}

count_lines() {
    wc -l < "$1" 2>/dev/null | tr -d ' '
}

rel() {
    echo "${1#$run_dir/}"
}

banner() {
    echo ""
    echo -e "${BOLD}${YELLOW}━━━ $1: $2 ━━━${RESET} ${DIM}$(date '+%H:%M:%S')${RESET}"
    echo ""
}

current_file=""
last_mtime=""
last_lines=0
waiting_announced=false

while true; do
    entry=$(latest_md)

    if [ -z "$entry" ]; then
        if ! $waiting_announced; then
            echo -e "${DIM}No artifacts yet — waiting for the first one...${RESET}"
            waiting_announced=true
        fi
        sleep "$INTERVAL"
        continue
    fi
    waiting_announced=false

    mtime="${entry%% *}"
    file="${entry#* }"
    lines=$(count_lines "$file")

    if [ "$file" != "$current_file" ]; then
        # A different artifact took over as the newest.
        banner "Now watching" "$(rel "$file") (${lines} lines)"
        if [ "${lines:-0}" -gt "$MAX_LINES" ]; then
            echo -e "${DIM}… last ${MAX_LINES} of ${lines} lines${RESET}"
            tail -n "$MAX_LINES" "$file"
        else
            cat "$file" 2>/dev/null
        fi
        current_file="$file"
        last_mtime="$mtime"
        last_lines="${lines:-0}"

    elif [ "$mtime" != "$last_mtime" ]; then
        # Same artifact, rewritten. Show only what was added when it grew;
        # a shrink means a full rewrite, so show the tail instead.
        if [ "${lines:-0}" -gt "$last_lines" ]; then
            banner "Updated" "$(rel "$file") (+$(( lines - last_lines )) lines)"
            sed -n "$(( last_lines + 1 )),\$p" "$file" 2>/dev/null
        else
            banner "Rewritten" "$(rel "$file") (${lines} lines)"
            tail -n "$MAX_LINES" "$file" 2>/dev/null
        fi
        last_mtime="$mtime"
        last_lines="${lines:-0}"
    fi

    sleep "$INTERVAL"
done
