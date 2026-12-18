---
name: remote-job
description: Run and inspect a project job on a remote SSH host.
---

# Run a remote job

Identify the host, user, remote checkout, command, and expected output. Use the tailscale-ssh or provision-vast skill where applicable. Verify the local revision and relevant uncommitted changes. Inspect the remote checkout, current revision and worktree before running; preserve remote changes. If the requested code is not available remotely, explain what is missing; do not silently push, reset, or overwrite work. Synchronize only when authorized and verify the resulting revision.

For long-running jobs use a uniquely named tmux session or another available detached process manager, with a known log path. Record the exact command and environment requirements without exposing credentials. Verify the process started and inspect its log. Before retrying, check whether the previous job is still running. Report the host, revision, command, session, log, and status.
