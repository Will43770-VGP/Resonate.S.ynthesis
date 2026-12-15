#!/bin/bash
# SessionStart hook. Whatever this script prints is added to Claude's context.
#  - startup / clear: startup-mode briefing plus the research corpus index
#  - compact:         the corpus index again (the summary may have dropped it)
#  - resume:          nothing (the context is already there)
set -euo pipefail

cd "${CLAUDE_PROJECT_DIR:-.}"

input="$(cat || true)"
source="$(printf '%s' "$input" | grep -o '"source"[[:space:]]*:[[:space:]]*"[a-z]*"' | grep -o '"[a-z]*"$' | tr -d '"' || true)"
source="${source:-startup}"

print_corpus() {
  if [ -f corpus/INDEX.md ]; then
    echo
    echo "RESEARCH CORPUS (loaded automatically; use the corpus skill to search, add or audit):"
    cat corpus/INDEX.md
    if [ -f corpus/claims.md ]; then
      echo
      cat corpus/claims.md
    fi
  fi
}

case "$source" in
  startup|clear)
    branch="$(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo unknown)"
    last_commit="$(git log -1 --format='%h %s (%cr)' 2>/dev/null || echo none)"
    changes="$(git status --porcelain 2>/dev/null | wc -l | tr -d ' ')"
    cat <<MSG
STARTUP MODE is active for this session (see "Startup mode" in CLAUDE.md).
Repo state: branch ${branch}; last commit ${last_commit}; ${changes} uncommitted change(s).
In your first reply, before anything else: orient in one or two lines (project, branch,
last commit, uncommitted changes, number of papers in the corpus), say whether the Firecrawl
Research Index and Consensus tools are connected, restate the request in one line and name the
protocol it falls under (research, code or writing). Then do the work. For any question that
depends on published research, check the corpus below first, then follow the Research protocol
in CLAUDE.md. Startup mode ends after that first reply.
MSG
    print_corpus
    ;;
  compact)
    print_corpus
    ;;
  *)
    exit 0
    ;;
esac
