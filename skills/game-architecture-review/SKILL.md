---
name: game-architecture-review
description: Review whether a game architecture covers its design requirements. Use to trace a mechanic or system through implementation and tests, check architectural decision conflicts, or review compatibility with the pinned engine and target platforms.
license: MIT
---

# Game architecture review

Adapted from the Claude Code Game Studios `architecture-review` workflow for AI coding agents and repositories with their own document and test layouts.

1. Find the project’s current game design, architecture decisions, engine and renderer versions, supported platforms, and relevant tests or playtest records. For a focused review, inspect the named mechanic and the systems it depends on.
2. Trace each material design requirement to its owning system or decision, implementation entry point, and evidence. Cite file paths and identify the step at which the trace ends. Distinguish design gaps, implementation gaps, and verification gaps.
3. Check system boundaries where a conflict can affect a player. Look for competing owners of state, inconsistent transitions around pause, loading, or failure, and assumptions about save compatibility or simulation determinism where relevant. Verify version-sensitive engine or platform assumptions against the pinned versions.
4. Report the player-facing consequence and a concrete check or correction for each finding, with the highest impact first. Mark requirements you could not assess and name the missing evidence. Include a traceability table when multiple requirements cross multiple systems.
