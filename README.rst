=================
python-boilerplate
=================

This repository is a `Copier <https://copier.readthedocs.io/>`_ template for
Python projects using Jinja2-rendered project metadata, documentation, and CI
configuration.

Generate a project
==================

Install Copier in an isolated environment, then run::

    pipx install copier
    copier copy https://github.com/j-moralejo-pinas/python-boilerplate.git my-project

Copier prompts for the project name, description, Python versions, workflow,
repository topics, and maintainer information. Answers are stored in
``.copier-answers.yml`` in the generated project.

Update a generated project
===========================

From the generated project, run::

    copier update

Review the diff before committing. Template releases are Git tags, so use a
tag when reproducibility matters, for example ``copier copy --vcs-ref v2 ...``.

Repository creation
===================

The companion ``ci-cd-python`` repository provides scripts that create a GitHub
repository and invoke this template with non-interactive answers when desired.

Codex credentials and permissions
=================================

The project Codex wrapper generates a local configuration from
``.codex/config.base.toml`` and the ``agent`` section of an encrypted SOPS
file. Shell commands use a project GitHub token, isolated Git configuration,
and a separate SSH agent. The sandbox restricts filesystem and network access;
change the base configuration deliberately when a project needs more access.

Install Codex, SOPS, age, OpenSSH and direnv. Generated projects include SOPS,
age and OpenSSH in their Nix development shell. From the project root, create
a dedicated age identity and an initial encrypted file (keep the identity
private and back it up securely)::

    mkdir -p ~/.config/sops/age secrets
    age-keygen -o "$HOME/.config/sops/age/$(basename "$PWD").key"
    export SOPS_AGE_KEY_FILE="$HOME/.config/sops/age/$(basename "$PWD").key"
    printf '{"agent":{},"agent_ssh_keys":{}}' | sops encrypt --input-type json --output-type json --age "$(age-keygen -y "$SOPS_AGE_KEY_FILE")" /dev/stdin > secrets/project.sops.json
    direnv allow
    .codex-bin/generate-codex-config

Commit the encrypted file if collaborators should share it; each collaborator
needs an age recipient added to the SOPS file and their own private identity.
Never commit the private identity or generated ``.codex/config.toml``. The
generated config contains plaintext secrets and is recreated when the wrapper
starts; regenerate it manually before opening a Codex editor session.

Add a GitHub token with ``.codex-bin/set-agent-secret GH_TOKEN`` (input is
hidden). Use ``--force`` to replace an existing value. Add a dedicated
passphrase-free SSH key with ``.codex-bin/set-agent-ssh-key NAME KEY_FILE``;
start and stop its isolated agent with ``.codex-bin/agent-ssh start`` and
``.codex-bin/agent-ssh stop``. The SSH agent socket lets Codex use those keys
while running; Git itself is restricted to HTTPS and the GitHub credential
helper only responds to github.com. Run ``codex`` from the direnv-enabled
project root to use the wrapper.

Agent remote access
-------------------

Generated projects include optional agent skills for Tailscale SSH and Vast.ai
provisioning. Configure the destination, verified SSH host keys, credentials,
and any additional network permissions for your environment before using them.
Vast.ai instance selection and bootstrap are project-specific; the skill guides
that workflow without imposing a machine type or installing a provisioner.
