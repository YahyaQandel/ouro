#!/usr/bin/env bash
# Pipeline monitor — watches .scratch/ for the active pipeline run and
# displays live status updates in the terminal.
#
# Usage:
#   ./scripts/pipeline-monitor.sh                    # auto-detect latest run
#   ./scripts/pipeline-monitor.sh <feature-slug>     # monitor specific run
#   ./scripts/pipeline-monitor.sh --clean            # wait for NEW run only

set -uo pipefail

BIN="$(cd "$(dirname "$0")" && pwd)"
# Project paths come from the project's pipeline.toml via the shared config
# resolver, so this script carries no project-specific paths of its own.
SCRATCH="$("$BIN/pipeline" config --get run_dir)"
MEMORY="$("$BIN/pipeline" config --get memory_dir)"
PROJECT_NAME="$("$BIN/pipeline" config --get name)"

# Colors
BOLD='\033[1m'
DIM='\033[2m'
GREEN='\033[32m'
YELLOW='\033[33m'
RED='\033[31m'
CYAN='\033[36m'
BLUE='\033[34m'
RESET='\033[0m'

CLEAN_MODE=false
slug=""
if [ "${1:-}" = "--clean" ]; then
    CLEAN_MODE=true
else
    slug="${1:-}"
fi

# Terminal size for padding
COLS=$(tput cols 2>/dev/null || echo 60)
LINES_TERM=$(tput lines 2>/dev/null || echo 40)

# Pad a line to full terminal width so shorter redraws overwrite longer ones
pad_line() {
    printf "%-${COLS}s" "$1"
}

# Snapshot existing .scratch/ dirs at startup so --clean can ignore them
if $CLEAN_MODE; then
    EXISTING_SLUGS=""
    if [ -d "$SCRATCH" ]; then
        EXISTING_SLUGS=$(ls -d "$SCRATCH"/*/ 2>/dev/null | xargs -I{} basename {} 2>/dev/null | sort)
    fi
fi

find_latest_slug() {
    if [ ! -d "$SCRATCH" ]; then
        echo ""
        return
    fi
    if $CLEAN_MODE; then
        # Only consider directories that did NOT exist at startup
        local candidate
        for dir in $(ls -td "$SCRATCH"/*/ 2>/dev/null); do
            candidate=$(basename "$dir" 2>/dev/null)
            if ! echo "$EXISTING_SLUGS" | grep -qx "$candidate" 2>/dev/null; then
                echo "$candidate"
                return
            fi
        done
        echo ""
    else
        # Most recently modified directory in .scratch/
        ls -td "$SCRATCH"/*/ 2>/dev/null | head -1 | xargs basename 2>/dev/null || echo ""
    fi
}

render_to_buffer() {
    # Build all output into $BUFFER, then print it once with cursor-home.
    # This eliminates the blank-frame blink that clear causes.
    BUFFER=""
    buf() { BUFFER+="$1"$'\n'; }

    buf "$(echo -e "${BOLD}${CYAN}═══════════════════════════════════════════════════════${RESET}")"
    buf "$(echo -e "${BOLD}${CYAN}  ${PROJECT_NAME} AGENT PIPELINE MONITOR${RESET}")"
    buf "$(echo -e "${BOLD}${CYAN}═══════════════════════════════════════════════════════${RESET}")"
    buf "$(echo -e "${DIM}  $(date '+%Y-%m-%d %H:%M:%S')  |  Refreshing every 2s${RESET}")"
    if $CLEAN_MODE && [ -z "$slug" ]; then
        buf "$(echo -e "${DIM}  Mode: ${YELLOW}Clean start${RESET}${DIM} — waiting for new pipeline...${RESET}")"
    else
        buf "$(echo -e "${DIM}  Feature: ${slug:-waiting for pipeline...}${RESET}")"
    fi
    buf ""
}

buf_status_table() {
    local status_file="$SCRATCH/$slug/pipeline-status.md"
    if [ ! -f "$status_file" ]; then
        buf "$(echo -e "${YELLOW}  Waiting for pipeline-status.md...${RESET}")"
        return
    fi

    buf "$(echo -e "${BOLD}  PIPELINE STATUS${RESET}")"
    buf "  ──────────────────────────────────────────────────"

    # Parse the markdown table from pipeline-status.md
    while IFS= read -r line; do
        # Skip header separators
        [[ "$line" =~ ^[[:space:]]*\|.*---.*\| ]] && continue
        # Skip empty lines
        [[ -z "${line// /}" ]] && continue

        # Color-code based on status
        if [[ "$line" == *"✅"* ]] || [[ "$line" == *"Complete"* ]]; then
            buf "$(echo -e "  ${GREEN}${line}${RESET}")"
        elif [[ "$line" == *"🔄"* ]] || [[ "$line" == *"In Progress"* ]]; then
            buf "$(echo -e "  ${YELLOW}${line}${RESET}")"
        elif [[ "$line" == *"❌"* ]] || [[ "$line" == *"Failed"* ]]; then
            buf "$(echo -e "  ${RED}${line}${RESET}")"
        elif [[ "$line" == *"⏳"* ]] || [[ "$line" == *"Pending"* ]]; then
            buf "$(echo -e "  ${DIM}${line}${RESET}")"
        else
            buf "  $line"
        fi
    done < "$status_file"
    buf ""
}

buf_active_agent() {
    local status_file="$SCRATCH/$slug/pipeline-status.md"
    if [ ! -f "$status_file" ]; then
        return
    fi

    # Find the currently active agent (In Progress line)
    local active
    active=$(grep -E "(🔄|In Progress)" "$status_file" 2>/dev/null | head -1 || echo "")

    if [ -n "$active" ]; then
        buf "$(echo -e "${BOLD}${YELLOW}  ► ACTIVE: ${active}${RESET}")"
    else
        # Check if all done
        local pending
        pending=$(grep -cE "(⏳|Pending)" "$status_file" 2>/dev/null || echo "0")
        if [ "$pending" = "0" ]; then
            buf "$(echo -e "${BOLD}${GREEN}  ► PIPELINE COMPLETE${RESET}")"
        fi
    fi
    buf ""
}

buf_artifacts() {
    local dir="$SCRATCH/$slug"
    buf "$(echo -e "${BOLD}  ARTIFACTS${RESET}")"
    buf "  ──────────────────────────────────────────────────"

    for f in memory-brief.md spec.md dev-report.md arch-review.md test-report.md automation-report.md; do
        if [ -f "$dir/$f" ]; then
            local size
            size=$(wc -l < "$dir/$f" 2>/dev/null | tr -d ' ')
            buf "$(echo -e "  ${GREEN}✓${RESET} $f ${DIM}(${size} lines)${RESET}")"
        else
            buf "$(echo -e "  ${DIM}· $f${RESET}")"
        fi
    done
    buf ""

    # Agent logs
    if [ -d "$dir/agent-logs" ]; then
        buf "$(echo -e "${BOLD}  AGENT LOGS${RESET}")"
        buf "  ──────────────────────────────────────────────────"
        for f in "$dir/agent-logs/"*.md; do
            [ -f "$f" ] || continue
            local name size
            name=$(basename "$f")
            size=$(wc -l < "$f" 2>/dev/null | tr -d ' ')
            buf "$(echo -e "  ${GREEN}✓${RESET} $name ${DIM}(${size} lines)${RESET}")"
        done
        buf ""
    fi

    # Bugs
    if [ -d "$dir/bugs" ] && [ "$(ls -A "$dir/bugs" 2>/dev/null)" ]; then
        local bug_count
        bug_count=$(ls "$dir/bugs/"*.md 2>/dev/null | wc -l | tr -d ' ')
        buf "$(echo -e "${BOLD}  ${RED}BUGS: ${bug_count}${RESET}")"
        buf "  ──────────────────────────────────────────────────"
        for f in "$dir/bugs/"*.md; do
            [ -f "$f" ] || continue
            buf "$(echo -e "  ${RED}•${RESET} $(basename "$f" .md)")"
        done
        buf ""
    fi
}

buf_memory_stats() {
    buf "$(echo -e "${BOLD}  MEMORY${RESET}")"
    buf "  ──────────────────────────────────────────────────"

    local episodes observations lessons strategies
    episodes=$(find "$MEMORY/episodes" -name '*.yaml' 2>/dev/null | wc -l | tr -d ' ')
    observations=$(find "$MEMORY/observations" -name '*.yaml' 2>/dev/null | wc -l | tr -d ' ')
    lessons=$(find "$MEMORY/lessons" -name '*.yaml' 2>/dev/null | wc -l | tr -d ' ')
    strategies=$(find "$MEMORY/strategies" -name '*.yaml' 2>/dev/null | wc -l | tr -d ' ')

    buf "$(echo -e "  Episodes: ${BLUE}${episodes}${RESET}  |  Observations: ${YELLOW}${observations}${RESET}  |  Lessons: ${GREEN}${lessons}${RESET}  |  Strategies: ${CYAN}${strategies}${RESET}")"

    # Show metrics if available
    if [ -f "$MEMORY/metrics.yaml" ]; then
        local total success
        total=$(grep "^total_runs:" "$MEMORY/metrics.yaml" 2>/dev/null | awk '{print $2}')
        success=$(grep "^successful_runs:" "$MEMORY/metrics.yaml" 2>/dev/null | awk '{print $2}')
        if [ "${total:-0}" != "0" ]; then
            buf "  Runs: ${total}  |  Successful: ${success}  |  Rate: $(echo "scale=0; ${success:-0} * 100 / ${total}" | bc)%"
        fi
    fi
    buf ""
}

# Hide cursor, restore on exit
tput civis 2>/dev/null
trap 'tput cnorm 2>/dev/null; exit' INT TERM

# Clear once at start
clear

# Main loop
while true; do
    # Auto-detect slug if not provided
    if [ -z "$slug" ]; then
        slug=$(find_latest_slug)
    fi

    # Build entire frame into BUFFER
    render_to_buffer

    if [ -z "$slug" ] || [ ! -d "$SCRATCH/$slug" ]; then
        if $CLEAN_MODE; then
            buf "$(echo -e "${GREEN}  Ready for a new pipeline run.${RESET}")"
            buf "$(echo -e "${DIM}  Ignoring existing .scratch/ directories from previous runs.${RESET}")"
            buf "$(echo -e "${DIM}  Start one with: Run the agent pipeline on <issue key>${RESET}")"
        else
            buf "$(echo -e "${DIM}  No active pipeline run found in .scratch/${RESET}")"
            buf "$(echo -e "${DIM}  Start one with: Run the agent pipeline on <issue key>${RESET}")"
        fi
        buf ""
        buf_memory_stats
    else
        buf_active_agent
        buf_status_table
        buf_artifacts
        buf_memory_stats
    fi

    buf "$(echo -e "${DIM}  Press Ctrl+C to exit${RESET}")"

    # Move cursor to top-left and print the full frame at once.
    # Erase any leftover lines from a previous longer frame.
    printf '\033[H'
    echo -n "$BUFFER"
    tput ed 2>/dev/null

    sleep 2
done
