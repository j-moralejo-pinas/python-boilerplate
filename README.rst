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
