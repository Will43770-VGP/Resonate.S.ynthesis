---
name: corpus
description: Load, search, extend and audit the project's research corpus in corpus/ (verified paper notes behind Resonance Synthesis, plus checks of the README's claims). Use whenever a question touches model collapse / MAD, coupling, coherence or participation ratio, entropy injection, criticality or edge of chaos, or any claim the project makes about the literature; when the user says "load the corpus", "what do we have on X", "add this paper", or "check this claim"; and before running a new paper search, to avoid repeating work.
---

# Research corpus

The corpus is the project's own verified library. Every paper in it was found through Firecrawl's
Research Index and carries a verbatim quote of its finding. The index is loaded at session
start by the SessionStart hook, so the list of papers is already in context. This skill is for
going deeper.

Files:
- `corpus/INDEX.md`: one line per paper (generated; never edit by hand)
- `corpus/papers/<author>-<year>-<topic>.md`: one note per paper
- `corpus/claims.md`: README claims rated against the evidence
- `corpus/build_index.sh`: rebuilds INDEX.md

## Load (no specific question yet)

Read `corpus/INDEX.md` and `corpus/claims.md`. Summarise in a few lines: how many papers, the
topics covered, which README claims are supported or untested, and the obvious gaps.

## Answer a question

1. Check the corpus first: `grep -ril "<term>" corpus/papers` and read the matching notes.
2. Answer from the notes, quoting them and linking each paper.
3. If the corpus doesn't cover the question, say so, then follow the Research protocol in
   CLAUDE.md. Offer to add what you find.

## Add a paper

Only add a paper you have seen in a Firecrawl Research Index result in this session.
1. Copy the quote **verbatim** from the abstract or from `firecrawl_research_read_paper`.
   Never paraphrase inside quote marks. Set `quote_source` to say where it came from.
2. Create `corpus/papers/<firstauthor>-<year>-<short-topic>.md` with this frontmatter:
   `id, title, authors, year, link, status, topics, summary, quote_source, added`.
   - `status`: say "peer-reviewed (venue)" only if the tool result shows the venue or a journal
     DOI. Otherwise "arXiv preprint (published version not checked)" or similar.
   - `summary`: one line, plain language. It's what appears in the index.
   - `topics`: reuse existing topic tags where they fit (see INDEX.md).
3. Body: `## Finding` (the quote), `## Relevance` (how it bears on Resonance Synthesis), and
   `## Caveats` when there are any.
4. Run `corpus/build_index.sh`.
5. If the paper supports, weakens or contradicts a README claim, update `corpus/claims.md`.
   Add disagreeing papers as readily as agreeing ones.

## Audit claims

For each row in `corpus/claims.md`, check whether newer papers change it. Use
`firecrawl_research_related_papers` on the key papers to find citers. Update the status and
evidence, and change the "Last reviewed" date. Never upgrade a claim to "supported" without a
paper in the corpus that supports it.
