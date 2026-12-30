---
this_file: AGENTS.md
---

# Fontport: guide for contributors

Fontport connects FontLab to real FontParts objects and to UFO and DesignSpace data. It does not replace the namespaces of FontParts, defcon, fontTools or ufoLib2.

## Owner priority: functional progress first

Make large, swift advances in working functionality. Start with visible user problems and useful, coherent features. This sets the work order and replaces older requirements to finish exhaustive tests or test infrastructure before ordinary implementation.

- Keep packages compatible. Check shared APIs, imports and lazy aliases, data formats, dependency direction, object ownership and lifetime, installers, launchers and examples. Change a provider and its users together, keep supported behaviour and avoid dependency cycles.
- While you implement, use the smallest useful smoke checks and focused regression tests. Exhaustive coverage, broad performance studies and full acceptance matrices follow in a later testing pass. Build test infrastructure only for a concrete defect or a necessary safety limit. Review paperwork must not become the main project.
- Record deferred checks and known limits plainly. Never call untested native, installed or published behaviour verified.
- Keep mandatory delivery hooks, preservation rules, licence and privacy obligations, repository exclusions and native or publication holds. When one action is held, continue other authorized work.
- Limit the time for supporting investigation. When focused checks show a usable increment, go on with the next feature or shared fix.

## Layout and ownership

| Path | Content |
| --- | --- |
| `src/fontlab_fontport/` | Public package and the FontLab backend (`host.py`); see the module map in [README](README.md#module-map) |
| `tests/` | Offline tests. `tests/native_drivers/` holds scripts for FontLab |
| `tests_docs/` | Tests of the documentation site |
| `examples/`, `Scripts/` | Examples on owned fonts and demos on sample data |
| `tools/fontparts-coverage.py` | Maintains the FontParts coverage report |
| `src_docs/`, `docs/` | Source of the site; generated site |

- Fontport owns the FontParts, UFO and DesignSpace adapters, including the FontLab backend and the DesignSpace export and import. It has no UI.
- FontLab editors and helpers for the feature code of the active font are in `fontlabapp.fontui`. General UI and script helpers are in `fontlabapp`. Glyphs.app compatibility and Vanilla are in `fontlab_glyport`.
- `fontlab_fontport.ui` only raises an `ImportError` with the new location. Add no UI there.
- Scripts use App through `fly`. Fontport itself uses relative imports. Its only imports of App are lazy: `fontlabapp.core.edit_guards` in `host.py` and `fontlabapp.fontui.feature_blocks` in the deprecated forwarder.
- Keep native and Qt imports lazy.

## Commands

Use arm64 Python 3.11; a plain `3.11` can select x86_64. The sibling checkouts `../fontlab-fontlabapp`, `../fontlab-python-pens` and `../fontlab-fly` are required. App must meet `fontlab-fontlabapp>=1.2.0`; do not invent a version for it.

```sh
./test.sh -q                                    # all tests
./test.sh -q tests/test_fast_reads.py           # one file
```

`./test.sh` uses `../fontlab-fontlabapp` or `FONTLABAPP_DIR`. The README has the longer recipe with lint (`fontport_check`). Batch tests need an installed Fontport, because their child process runs `python -I`. The compile tests need `ufo2ft>=3.9.1`. `uv.lock` selects the sibling App and Pens.

The site needs Python 3.13 and the locked packages:

```sh
uv venv --python 3.13 .docs-venv && . .docs-venv/bin/activate
uv pip install --require-hashes -r src_docs/requirements.txt
sh src_docs/build.sh
python -m unittest discover -s tests_docs -v
```

- Write in `src_docs/md/`; never edit `docs/` by hand. Every push to `main` builds the site in CI and commits it. A local build also changes `docs/`: build in a copy, because the push gate refuses a changed tree.
- `src_docs/md/index.md` repeats the text of the README. Change both; a test compares them.
- `tests_docs/test_site.py` pins the hash of the nine guides. Update a hash only after you checked the changed guide. The push gate does not run these tests.
- Another test compares the App version in README, DEPENDENCIES and AGENTS with `pyproject.toml`.
- The workflow must not request a Pages build or a Pages permission; a test checks this.

## FontLab traps

- FontLab 9.2.9835 never frees the strings and `fl*` objects that its getters return to Python (Fontlab/fl#8772). In a loop over a whole font read names, Unicode values and layers from `package.fgPackage` and `fgGlyph.layers`. FontGate layer names lack the location (`Brace:wt=400` becomes `Brace`): do not use them as layer names without a check. A FontGate name is exact only when it contains a colon, or is a master that occurs once in the glyph; read any other glyph from FontLab.
- `NativeFontBackend._glyph_layers` does this check; use it. FontGate shows a layer that a script adds, renames or removes only after `notifyChangesApplied` or `flGlyph.update()`.
- FontGate changes names for its own use. Before you replace a FontLab read with a FontGate read, prove that both give the same values. A test with stand-ins cannot show a difference in FontLab.
- Use the PythonQt and the event loop of FontLab. Widgets are in `PythonQt.QtGui`, `QObject` is in `PythonQt.private`. Do not load PySide or PyQt and do not create a `QApplication`.
- Keep editor handles alive and disconnect your signals before deferred deletion. Keep Python state on Python objects, not on native widgets. Call protected event handlers explicitly instead of with `super()`.
- An exception while painting can crash FontLab. End an active painter in `finally`.
- Never read `fgPackage` of an `flPackage` that is not registered. Do not add bare `fgGlyph` objects to a package before MCP kerning calls. Both have crashed FontLab.
- Use absolute file paths. A save through MCP writes a copy and keeps the dirty state and the source path. Read `__has_history_changes`, not the modified flag of the window.
- A history notification needs the layer and the glyph in one list. Keep the extra checkpoint and do not promise exactly one Undo step.
- Copies of native shapes can change raw node flags and lose shape notes, and reopening a VFJ can change node types. Compare topology and unrelated data.
- FontLab rounds fractions in anchors, and in kerning on Redo. Keep the refusals. Moving an existing anchor to the origin needs its own Redo proof.
- Do not notify automatic layers or hide date changes from queued updates. Reading `flGlyph.fgGlyph` for metadata can clear the FontGate copy of the note.

## Work and delivery

- Read [PLAN](PLAN.md) and [TODO](TODO.md) first. Name the task, find all callers, tests, fixtures, exports and documentation, and make the smallest complete change.
- Run a graph impact check before you change a symbol and a graph change check before a commit. A stale, unknown, empty or partial result proves nothing: check the source.
- For graph work in a separate clone or worktree, set `GITNEXUS_HOME` and `GITNEXUS_STORAGE_PATH` to two separate folders of the task, and `GITNEXUS_LBUG_EXTENSION_INSTALL=load-only`, before the first command. Do not use the global MCP server, `list-repos` or global setup there, and do not edit the global registry without review. Record the commands and the environment. If a command wrote outside the task folders, keep the evidence and get a separate review before you integrate; a repair may change only your own entry in the current file. Never restore an old copy of the registry.
- Work in a fresh clone or worktree of `origin/main`. Never pull, switch, reset, rebase, stash or clean the owner's checkout or the worktree of another agent. Preserve owner edits, branches, indexes, tags, licences, sealed evidence, reference corpora, archives, recovery data and private data.
- You may delegate bounded work as the workspace guide describes. One writer for each worktree, and a separate read-only reviewer. Agents that get a delegated task never commit, push or tag.
- Before you push, fetch again and merge `origin/main`. Resolve conflicts by keeping the intent of both sides and every CHANGELOG, PLAN and TODO entry. Repeat the checks on the merged tree and get an independent review. Then push to `main` without force, and verify the remote commit and its CI. A local tracking ref proves nothing.
- Never use `--no-verify`, never bypass a hook, never force-push and never rewrite history.
- Do not run a formatter over the repository. Some files are generated or pinned by their hash.
- Remove old branches or files only after you proved that their work is integrated or recoverable and that nobody uses them.
- Commit, push, tag, publish and delete only when the task authorizes it. Read Git with `GIT_OPTIONAL_LOCKS=0 git --no-optional-locks`.
- Each complete changed production module keeps at least 80 % coverage.
- CHANGELOG holds finished, verified work. TODO is a flat list of open work and open checks. PLAN holds the larger remaining work.
- Respect the repository exclusions of the workspace guide: never open, search, build, change or push an excluded repository. TypeRig is for reading only; do not copy its code without its licence.
- Put no credentials, private configuration, private font data or machine paths in the repository.
- Report defects of FontLab, FontGate, pyfontgate and Proteus only as issues in [fontlab/fl](https://github.com/fontlab/fl/issues), with a small reproducer without private data and a suggested change. Do not open pull requests in those repositories and never edit a local copy of their C++ source.
- Issue 123 is paused by the owner. Do not resume it. The Issue 207 candidate is separate from the current source: compare it with later work before you integrate any of it.

## Release

1. Put the entries under `## X.Y.Z — date` in CHANGELOG and commit.
2. Run the push gate by hand in the workspace checkout: `bash ../.metaswarm/quality.sh coverage . fontlab-fontport`. The `pre-push` hook runs the same gate. It refuses uncommitted and untracked files, new lint errors and failed tests.
3. Run `./release.py`. `uvx gitnextver` commits and tags, `./build.py` builds the tag, then the branch and the tag are pushed together. Every pushed `vX.Y.Z` tag starts `release.yml`, which makes the GitHub release and uploads to PyPI with trusted publishing; no token is needed. `./publish.py` does the same and waits for PyPI.
4. The tag is made before the push. If the gate fails then, delete the local tag, fix the fault and start again.
5. Release App before packages that need a newer App. Verify the tag, CI, the GitHub release and PyPI separately.

`install.vfpy` is a generated stub for Instamix. Keep it byte-identical in every installer repository.

## Tests in FontLab

- Tests outside FontLab use stand-ins. They do not prove FontLab behaviour, Undo, saved files or a clean install.
- One native run at a time. Use the workspace lock for live scripts.
- You may test and edit the font that is open in FontLab 9, and save it when that helps. If no font is open, open one of the VFJ files that the owner put on the desktop for agents. Do not change FontLab preferences, Output folders or global update queues. Do not quit or restart FontLab, and do not close fonts from Python: that has crashed it.
- Install only released, checked packages into the FontLab user folder. Record the installed version first, so that it can be restored. The owner manages the editable installs: a merge in an owner checkout can change FontLab at its next start.
- Check the import origin of the installed code. For a change to a font compare the whole font after Apply, Undo, Redo, save and reopen.
- A remote script must end within five seconds. A timeout of the client does not stop the script in FontLab. Never clear pending async exceptions.
- FontLab keeps the memory of a long test run. Watch it, and ask the owner for a restart before it fills the disk.
- Call a constructor from FontLab or FontGate (`fg*`, `fl*`) only with arguments that the C++ source or an earlier test proves. A wrong call can crash FontLab and lose open documents. Do not probe unknown attributes of `fgShape`.
- An editable install can hide this checkout. With no live handles, remove old modules, put this `src` first and check the import origin.
- Do not close a font while its Save Changes dialog is open.
