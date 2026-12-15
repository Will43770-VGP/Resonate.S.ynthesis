#!/bin/bash
# SessionStart hook: puts each new session into "startup mode".
# Whatever this script prints is added to Claude's context at session start.
set -euo pipefail

cd "${CLAUDE_PROJECT_DIR:-.}"

# Which kind of start this is: startup, resume, clear or compact.
input="$(cat || true)"
source="$(printf '%s' "$input" | grep -o '"source"[[:space:]]*:[[:space:]]*"[a-z]*"' | grep -o '"[a-z]*"$' | tr -d '"' || true)"

# Startup mode only on a fresh start or after /clear. A resumed or compacted
# session already has its context, and CLAUDE.md is reloaded either way.
case "${source:-startup}" in
  startup|clear) ;;
  *) exit 0 ;;
esac

branch="$(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo unknown)"
last_commit="$(git log -1 --format='%h %s (%cr)' 2>/dev/null || echo none)"
changes="$(git status --porcelain 2>/dev/null | wc -l | tr -d ' ')"

cat <<MSG
STARTUP MODE is active for this session (see "Startup mode" in CLAUDE.md).
Repo state: branch ${branch}; last commit ${last_commit}; ${changes} uncommitted change(s).
In your first reply, before anything else: orient in one or two lines (project, branch,
last commit, uncommitted changes), say whether the Firecrawl Research Index and
Consensus tools are connected, restate the request in one line and name the protocol
it falls under (research, code or writing). Then do the work. For any question that
depends on published research, follow the Research protocol in CLAUDE.md.
Startup mode ends after that first reply.
MSG
