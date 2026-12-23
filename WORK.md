---
this_file: WORK.md
---

## 2026-12-23 — 1.2.20 documentation

The README, site pages and contributor guidance now match the branch’s kerning,
dependency and build contracts. The release entries cover the four commits
since v1.2.19. Every existing TODO still has an open check.

Three focused documentation tests passed. README/index parity, guide hashes,
local links, shell syntax and the documentation-only diff passed source checks.

The record below gives the earlier source results at `f23f9f2`: 5,175 tests
passed, one skipped, and the optional compiler test, Ruff, strict site build
and 37 documentation tests passed. `a3a09b3` adds an export regression without
a separate test receipt here. This documentation pass leaves installed, live
FontLab, Windows, light-theme and generated-output checks open. Release CI,
GitHub, PyPI and published-site checks are also open.

## 2026-12-23 — Issue 280 T22 kerning review

The [native guide](src_docs/md/guides/NATIVE-BOUNDARIES.md) records the C++ group lookup and synchronization paths. The setter used by the fake follows `pyfontgate/fgkerning.cxx:741–746,765–771` and `FontGate/opentype/layout_kerning.h:460–463`. Zero erases a pair and an absent erase is harmless in `FontGate/opentype/layout_kerning.cpp:1019–1024,1061–1064`.

Regression tests reproduced stale deletion after group repair, pair insertion and a raw identity change that retained the same public name and value. Writes compare the original visible table and native keys before history. Plain dictionaries cannot authorize implicit deletion. Copy or edit a snapshot to retain its original read. Converting it to a plain dictionary discards its omission report.

The offline fixture replay matched 17,796 resolved pairs and 14 omissions. Reopened all nine master UFOs and compared their group and kerning tables. Repairing a missing group before a stale write named the two affected default-master pairs and preserved every raw value. This used native doubles with the fixture's kerning data. No live FontLab, Undo/Redo or VFJ save checks.

The unchanged `./test.sh` ran in a temporary copy because editable builds write into the sibling checkouts. Baseline 5,158 passed and one skipped. After review 5,175 passed and one skipped. The compiler test passed separately with ufo2ft. Changed modules reached 90–100% coverage. Ruff, the strict documentation build and all 37 documentation tests passed.

## 2026-12-23 — Issue 280 T22 kerning

The regression tests first reproduced the missing-group refusal and a separate case where the current master's groups masked a missing default-master group. Reads and write preflight now use the selected master's own groups. The public report is `font.kerning.unresolved(master=None)`. The lower-level `read_unresolved_kerning(package, master=None)` follows the current master when called without a name.

Replaying the supplied VFJ data through native fakes returned 17,796 pairs and reported 14 omissions across nine masters. One edit changed exactly one raw value. A saved and reopened UFO contained only resolved pairs. No FontLab session, native history or VFJ save was tested.

The other aggregate refusals remain in place. `read_groups` rejects reserved names, unknown class modes and ambiguous mappings. `blocks_from_info` rejects malformed or misordered feature records. `Designspace.from_native` validates axes and locations as one model. Glyph lib readers in `transfer.py` require every plist entry to decode.

The sandbox blocked editable builds in sibling checkouts. In a temporary copy with those siblings and the workspace GetGo corpus, `./test.sh` went from 5,151 to 5,158 passed with one skip. The optional compiler test passed separately with ufo2ft. Changed modules reached 85–100% coverage. Ruff, the strict documentation build and all 37 documentation tests passed.

## 2026-12-23 — Issue 280 cleanup

Removed the old workbench delivery checklist and generic branch audit. The recipe tests and installed checks remain open. The native driver tests, coverage tool and source distribution still use Issue 105 evidence.

Before and after, `./test.sh -q` passed 5,151 tests with one skip and 63 warnings. The optional compiler test passed separately with ufo2ft. Ruff passed. A strict build in a temporary copy passed all 37 documentation tests after updating the guide and manifest hashes for the 1.2.19 formatting changes and guide edits. No native run or publication.

## 2026-11-24 — Release and backlog review

Release v1.2.18 at `862f8c8` published the wheel and sdist through GitHub Actions. Both downloaded archives match the GitHub release hashes, and the sdist installer matches this checkout. PyPI identifies `fontlabcom/fontlab-fontport`, `release.yml` and environment `pypi` as the trusted publisher for both files. [Release run](https://github.com/fontlabcom/fontlab-fontport/actions/runs/44411658072).

On the merged source at `c5878ef`, the arm64 Python 3.11 suite passed 5,151 tests with one skip and 63 warnings using Instamix 1.0.18. All 37 Python 3.13 documentation tests passed. The release scripts passed Bash syntax checks and the local publishing handoff passed both its simulated success and workflow-failure checks.

[TODO.md](TODO.md) lists the remaining checks. Issue 271 still needs the cohort review and hook evidence and an installed macOS/Windows check. Issue 123 remains paused. Issue 255 requires D43 native admission.
