---
name: brainstorm-performance
description: Identify and record maintainable performance improvement ideas for this project.
---

# Brainstorm performance ideas

Read `.agents/performance/PERFORMANCE_IDEAS.md` and `PERFORMANCE_REJECTED.md`. Inspect relevant code and, when useful, profile representative workloads or use existing benchmarks. Propose distinct ideas that preserve behavior, readability, and maintainability. Check both registries for equivalent ideas; reconsider a rejection only when the approach or conditions materially changed, and reference it.

Add ideas with `python scripts/performance_ideas.py add ID --description TEXT --rationale TEXT --scope TEXT`. Recheck for duplicates when working concurrently. Do not edit the registries directly or implement ideas unless requested.
