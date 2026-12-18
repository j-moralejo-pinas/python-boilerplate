---
name: profile-python
description: Profile a representative Python workload with py-spy and report hotspots.
---

# Profile Python

Choose a representative, bounded workload that reaches the phase of interest. Ensure its dependencies, services, and data are available. If py-spy is installed, wrap the actual Python command, for example:

```sh
py-spy record --output /tmp/python-profile.pyspy --format raw --full-filenames --subprocesses -- python -m your_package
```

Use a fresh output path and report failures, including profiler permission errors. Summarize the raw profile with `python .agents/skills/profile-python/scripts/summarize.py /tmp/python-profile.pyspy --limit 25`.

Inspect leading stacks and source. Report the command, workload, profile path, sample count, main hotspots and actionable findings. Inclusive percentages overlap; self samples belong to the leaf frame. Subprocess samples are combined. Distinguish startup and waits from the intended phase. Python stack samples do not fully explain native code or GPU execution.
