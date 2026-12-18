---
name: provision-vast
description: Find and provision a suitable Vast.ai instance and connect over SSH.
---

# Provision a Vast.ai instance

Determine the requested GPU or CPU, memory, storage, image, region, duration, maximum hourly price, and number of instances from the task or project configuration. Ask for missing constraints needed to select a suitable offer. Check current Vast.ai documentation and installed CLI help for the available commands and pricing. Search offers and present a concrete choice when the user's request does not already authorize its cost. Provisioning is billable; do not infer a budget from an example.

Use the configured Vast.ai API credentials without printing them or putting them in command arguments. Ensure an SSH public key is registered and the intended private key is available to the SSH client. Launch with a unique, recognizable label and record the offer, label, instance ID, price, creation time, and intended ownership in a local state file. Keep credentials out of the state file. If a launch returns an uncertain result, inspect the account for the label before retrying; do not create a duplicate while the first request may still complete.

Wait for the instance to become ready and retrieve its SSH host, port, and username from Vast.ai. Connect using the configured SSH identity and host-key checking. Verify the host key through a trusted channel before trusting it; report a missing or changed key rather than disabling checks. Apply only the setup requested for this project; do not transmit unrelated credentials. Check that setup succeeded and report connection details, instance ID, price, and any failures.

Track failed or interrupted instances so they can be reconciled. Destroy instances only when authorized by the task, including any explicitly agreed failure cleanup; verify the instance ID and confirm destruction. Do not delete state to bypass an uncertain launch. Keep state files and host keys local and out of version control.

The optional provisioner requires the `vastai` Python package and `VAST_API_KEY`. Run `python scripts/provision_vast.py --help` for options. Supply an explicit offer query, image, disk size and per-instance maximum hourly price. It tries distinct offers sequentially, records launches atomically, and retains failures by default; `--destroy-failed` explicitly permits cleanup. It does not race surplus candidates. Bootstrap is optional; select only needed secrets with repeated `--secret-env NAME`. Before sending any selected secrets it runs `scripts/check_git_redirects.sh` remotely.

Supply a verified `--known-hosts` file when available. For ephemeral instances where the user accepts trust on first use, `--trust-new-host-keys` accepts new keys but still rejects changed keys. If SSH or bootstrap fails, the tool stops and retains the instance by default. Review `.vast-provisioning.json` and the provider account before retrying; an interrupted pending launch must be reconciled before another launch.
