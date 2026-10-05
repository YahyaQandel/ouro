#!/usr/bin/osascript
-- Opens an iTerm2 dashboard with 3 panes for monitoring an agent pipeline.
--
-- Layout:
-- ┌──────────────────────────────────────┐
-- │                                      │
-- │    Claude Code (orchestrator)        │
-- │    Main session where you run the    │
-- │    pipeline                          │
-- │                                      │
-- ├──────────────────┬───────────────────┤
-- │                  │                   │
-- │  Pipeline Status │  Artifact Watch   │
-- │  (monitor.sh)    │  (watch.sh)       │
-- │                  │                   │
-- └──────────────────┴───────────────────┘
--
-- Generic: the project is whatever directory you run this from. Nothing here
-- is tied to a particular repo -- the scripts it launches resolve their own
-- paths from that project's pipeline.toml.
--
-- Usage (from the project root):
--   osascript <toolkit>/bin/pipeline-dashboard.applescript            # clean start
--   osascript <toolkit>/bin/pipeline-dashboard.applescript --resume   # latest existing run
--   osascript <toolkit>/bin/pipeline-dashboard.applescript <slug>     # a specific run
--   osascript <toolkit>/bin/pipeline-dashboard.applescript <slug> <project-dir>
--
-- Prefer the browser dashboard? Run `pipeline web` instead.

on run argv
    set monitorFlag to "--clean"
    set projectDir to (do shell script "pwd")

    if (count of argv) > 0 then
        set firstArg to item 1 of argv
        if firstArg is "--resume" then
            set monitorFlag to ""
        else
            set monitorFlag to firstArg
        end if
    end if
    if (count of argv) > 1 then
        set projectDir to item 2 of argv
    end if

    -- Directory holding this script, so the panes launch the sibling scripts
    -- rather than a path baked in at write time.
    set myPath to POSIX path of ((path to me) as text)
    set binDir to do shell script "dirname " & quoted form of myPath

    set cdInto to "cd " & quoted form of projectDir & " && "
    set monitorCmd to cdInto & "bash " & quoted form of (binDir & "/pipeline-monitor.sh")
    set watchCmd to cdInto & "bash " & quoted form of (binDir & "/pipeline-watch.sh")
    if monitorFlag is not "" then
        set monitorCmd to monitorCmd & " " & monitorFlag
        set watchCmd to watchCmd & " " & monitorFlag
    end if

    tell application "iTerm"
        activate
        set newWindow to (create window with default profile)

        tell current session of current tab of newWindow
            set name to "Orchestrator"
            write text cdInto & "echo '── Top pane: run your pipeline here ──' && echo 'Example: claude'"

            set bottomLeft to (split horizontally with default profile)
            tell bottomLeft
                set name to "Pipeline Status"
                write text monitorCmd

                set bottomRight to (split vertically with default profile)
                tell bottomRight
                    set name to "Artifacts"
                    write text watchCmd
                end tell
            end tell
        end tell
    end tell
end run
