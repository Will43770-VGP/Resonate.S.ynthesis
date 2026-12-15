# Resonate.S.ynthesis — working notes for Claude

The project is described in `README.md`: Resonance Synthesis, a governor that keeps
adaptive systems between collapse (repetition) and noise using three scalars:
coupling (κ), selective coherence (C_int) and entropy flux (H).

The goal is to add only true information. Claims about the literature must be checkable.

## Startup mode

A SessionStart hook (`.claude/hooks/session-start.sh`) runs at the start of each
new session and after `/clear`. It prints the repo state and tells Claude to begin in
startup mode. In startup mode, Claude's first reply, before anything else:

1. Orients: one line on what the project is, the current branch, the last commit and
   any uncommitted changes.
2. Checks which research tools are actually connected this session (Firecrawl
   Research Index, Consensus) and says if either is missing.
3. Restates the user's request in one line and names the protocol it falls under
   (research, code, or writing), then proceeds.

The hook also loads the research corpus index (`corpus/INDEX.md`) and the README claim
checks (`corpus/claims.md`) into context, at startup, after `/clear` and after compaction.

Startup mode ends after that first reply. It is orientation, not a gate: if the user's
first message is urgent or trivial, keep the orientation to a single line.

## Research corpus

`corpus/` is the project's verified paper library: one note per paper with a verbatim quote of
its finding, a generated index, and `claims.md`, which rates the README's claims against the
evidence. Use the `corpus` skill (`.claude/skills/corpus/SKILL.md`) to search it, add papers or
audit claims. Check the corpus before searching, and add papers that matter to it.

## Research protocol

Use this whenever an answer depends on what published research found.

1. **Paper index first.** Use Firecrawl's Research Index
   (`firecrawl_research_search_papers`, then `firecrawl_research_read_paper`) before
   general web search. It covers arXiv, PubMed, bioRxiv and medRxiv.
2. **Several framings.** Search the question at least two or three different ways;
   different wordings surface different papers.
3. **Read, don't skim.** Quote the passage that states the finding, from the full text
   when it's licensed. If only the abstract is available, say so.
4. **Follow the trail for claims that matter.** Use
   `firecrawl_research_related_papers` to check what a key paper cites and who cites
   it later. Look actively for results that disagree.
5. **Flag preprints.** arXiv, bioRxiv and medRxiv papers may not be peer reviewed. Say
   so, and check whether a later published version exists.
6. **Cross-check with Consensus** (peer-reviewed, abstract-level) when a claim is
   central. Agreement raises confidence; disagreement is worth reporting.
7. **Mind the coverage gaps.** Social science, engineering, law and the humanities
   are thin in the paper index. Not finding something there is not evidence it
   doesn't exist.
8. **Link every paper** to its arXiv or DOI page. Never cite a paper not seen in a
   tool result.
9. **Check the README's own claims the same way.** The "Fact-check" section of
   `README.md` should hold up to this protocol; if a claim can't be sourced, say so.
