---
name: test-performance-idea
description: Evaluate a tracked performance idea using representative workloads and reproducible comparisons.
---

# Test a performance idea

Use `python scripts/performance_ideas.py` for registry changes; see `--help`.

1. Claim an available idea with `claim ID --tester TESTER` using a unique tester; use the same tester for later commands. Record the baseline revision and relevant uncommitted changes, preserving user work.
2. Implement and test in a separate worktree or copy under matching baseline and candidate conditions. Set correctness tolerances and meaningful improvement thresholds before measuring. Choose representative workloads, fixed seeds or replays where relevant, warmup and repeated runs; account for noise.
3. Compare the changed code in isolation where practical, and check correctness and performance in representative end-to-end workloads. Outputs and side effects must match. Measure affected code as well as overall performance; report both and evaluate the improvement against the chosen threshold.
4. If correctness fails or improvement is not meaningful, use `reject ID --tester TESTER --reason TEXT --evidence TEXT`. Include workload, correctness, baseline and candidate measurements, units, variation, threshold, revision, date and reproduction conditions; mark unrun checks.
5. If checks pass, apply the candidate to the project, verify it matches, run correctness tests, report measurements and use `complete ID --tester TESTER`. Commit only if authorized.

If blocked, report the blocker and evidence rather than reject without a result. Keep the claim while working; use `release ID --tester TESTER` when relinquishing it. Clean up temporary work safely and preserve useful evidence.
