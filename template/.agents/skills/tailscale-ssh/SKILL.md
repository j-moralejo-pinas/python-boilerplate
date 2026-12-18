---
name: tailscale-ssh
description: Connect to a configured Tailscale machine over SSH.
---

# Connect over Tailscale

Identify the destination and SSH username from the user's request or trusted project configuration. The default tailnet is `tailaf47ac.ts.net`; use another tailnet if requested or configured. Do not assume the username matches the machine name. Check Tailscale connectivity and the SSH client configuration when needed. Use the project's SSH agent if configured (`.codex-bin/agent-ssh start`); do not expose private keys or forward the agent unless requested.

Connect with strict host-key checking, using the existing trusted known-hosts configuration. If the project maintains a dedicated verified host-key file, use it explicitly:

```sh
ssh -l USER -o StrictHostKeyChecking=yes \
  -o UserKnownHostsFile="$PWD/.codex/known_hosts" HOST.tailaf47ac.ts.net
```

Substitute the actual values. If the host key is missing or changed, stop and obtain a fingerprint through a trusted channel before adding or updating it; do not silently trust a scanned key. Report connectivity and authentication errors without revealing credentials. Remote changes require the same care for existing work as local changes.
