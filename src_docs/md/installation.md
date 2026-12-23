---
this_file: src_docs/md/installation.md
---

# Installation

Use FontLab 9.1 or later to edit live fonts. For standalone UFO work, install Fontport in Python 3.11 or later.

FontLab supplies `fontlab`, `fontgate`, `fontpr` and PythonQt. Use packages
built for FontLab’s Python 3.11 runtime and architecture. The owner manages editable
installs into FontLab; do not run host install/uninstall commands yourself. Canonical editable sources may differ from this worktree.

Standalone UFO and DesignSpace work uses the base package. Provide
`fontlab-python-pens>=1.0.0` from a matching source checkout or wheel when
the package index cannot supply it. The optional `fontlab` extra requires
`fontlab-fontlabapp>=1.2.0` for native edit guards and the legacy feature
forwarder. Provide App from a matching checkout or wheel as well.
For development, `[tool.uv.sources]` and `uv.lock` select the sibling
`../fontlab-python-pens` and `../fontlab-fontlabapp` checkouts.
See [dependencies](https://github.com/fontlabcom/fontlab-fontport/blob/main/DEPENDENCIES.md) for package roles and version policy.
