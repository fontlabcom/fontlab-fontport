---
this_file: PLAN.md
---

# Remaining work

Start with user-visible UFO feature and batch-recipe behavior across Fontport, App and Scriptmix. Check affected providers and consumers together. Keep FontParts, DesignSpace and UFO adapters in Fontport, UI and script helpers in App, and Glyphs compatibility in Glyport. Preserve upstream object identities, complete inputs and exact feature source. App consumers use the public `capabilities()` and `invalidate()` interfaces. Menu lookup and failed synchronization belong in App. The affine and UFO routes do not promise arbitrary interpolation or stem preservation.

Use focused checks during implementation. Keep source review, ordinary installed artifacts, released consumer behavior, native history and publication as separate results. Use the arm64 Python 3.11 checks in README, the existing 80% changed-module gate and the normal delivery hooks. Static, variable and non-Latin fixtures cover different native failure modes. Record installed versions and import origins and keep private fixture data out of upstream reports.

## Features and batch recipes

- Reconcile UFO feature source and batch-recipe behavior across the three packages. Qualify the exact feature-source integration from matching artifacts through native history and saved/reopened files. Literal U+2029 editing needs its own successful round trip.
- Check recipe-only No Font operation, explicit external Python selection, case/Unicode containment and no-overwrite checks. Keep complete inputs and independently verify reopened geometry and resources.
- Test matching recipe workbench archives in two fresh prefixes, then exercise the actual consumer, history, Undo/Redo and reopen. Check separate editor and panel close acknowledgements, terminal child/stdout/scratch cleanup, active-window isolation, dispatch/scheduling retries, the existing read budget and the first-EAGAIN stop without losing the next poll's data.

## Memory use in FontLab

- FontLab 9.2 never frees the strings and objects that its getters return (fontlab/fl#8772). Layer names and the glyph list of a layer come from FontGate where the names are exact. Prove this on a real font with location layers. Then move the other whole-font reads, starting with `glyph_summaries`, only where a live comparison shows equal values.

## Releases and installed consumers

- Publish the current version to PyPI after the live check of layer names. The release workflow uses GitHub trusted publishing.
- Test the installer on macOS and Windows on every supported Instamix route, including an old Pens checkout next to it and no uv. An older Pens must not silently satisfy `fontlab-python-pens>=1.0.0`. Preserve owner files through conflicts and partial failure.
- With released packages, exercise the generated startup recipes, the three report windows and the UFO, UI, history and reopen workflows. Preserve open documents.
- `uv.lock` selects the App checkout next to this one and the declared floor is 1.2.0. Settle the intended lock source with the owner before you refresh the optional integration metadata.
- Qualify the final wheel and sdist in clean environments with default dependencies: payload, licences, privacy and extracted tests. Keep default editing and saving, and keep strict history and persistence optional.

## Native adapters and object lifetime

Issue 123 remains paused. Keep the reconciliation of the Issue 207 candidate separate from its adoption.

- Reconcile Issue 207 with the current DesignSpace/UFO/fontParts boundary and preserve host data and origin guards. Qualify object lifetime, full-font history, failure paths and saved/reopened data through matching installed consumers.
- F1 I1 needs native duplicate-owner checks in both orders using stored `fgFont.keys()` names. Measure whole-font enumeration cost before changing repeated lookups. Verify registered-record Unicode writes on noncurrent fonts through no-op, refusal, Apply, Undo, Redo and reopen, preserving native-global notes, lib and unrelated fields.
- Check the shared canvas-history guard for glyph and auxiliary-layer writes and new glyph creation. Compare complete font/history snapshots for Font-window, canvas-owner, wrong-package, unreadable and off-thread cases. Package metadata/groups/features and detached transfer have separate ownership.
- Qualify all six App editor factories in FontLab, including apply/cancel, callbacks, refresh, close, deferred teardown and group/kerning sequence placement. Exercise active-font feature I/O with stale sources, inactive fonts and missing references, then verify master restoration and VFJ reopen.
- Qualify world registration, open/new/current/close ownership, refresh, selection/events and actual dirty/source-path semantics after save. Exercise affine preview, native axes and axis maps, batch cancellation/UI scheduling and reopened outputs.
- Recheck the documented live FontParts capabilities against the [1,797-row coverage ledger](src_docs/md/guides/FONTPARTS-COVERAGE.md). Preserve both classification columns, exact reproducers and the three fixture families for changed or unresolved behavior.

## Geometry and resources

- Issue 241 needs the TGlyph several-shape contour edit on an owned font. Check the supported unshared, untransformed contour shape, its neighboring shapes, whether the edit creates exactly one Undo row, Undo/Redo and VFJ reopen. Before widening refusals, check transformed shapes/layers in layer coordinates, every glyph sharing a shape, contours split across shapes or added without a contour shape, and component identity/transform on combined edits. Compare shape count, order, names, flags, notes and unrelated layer data. Check fractional anchors at 10.5/20.25 and hinted outlines with TrueType data through reopen.
- Recheck fractional pen writes after a fix for fontlab/fl#8638 or a change to direct node positioning. Switch between fonts with Round coordinates on and off and read the seeded coordinates back. Repeat the r31 native Redo comparison with the existing 1e-3 tolerance, including a genuine 0.1 difference.
- Independently qualify the isolated Task6c staged PNG/color transaction on current source and full-font packages/zips. Check faults, rollback, stale sources, handle lifetime, and native/no-resource writer limits. Complete ImageSet/DataSet collections and native resource parity, including resource loss in a parentless glyph copy.
- Qualify native multilayer, guideline and image interchange and detached orphans. Compare reopened outlines, node types, references and metrics. Document reviewed exclusions and file a privacy-safe FontLab issue for a reproduced upstream defect.

## Metadata, groups and kerning

- Issue 250 N3 needs a reliable signal or conservative refusal after Undo followed by an unrecorded edit clears Redo. Reproduce the missing stem-snap history row in FontLab 9.1 or later. After fontlab/fl#8633 is fixed, verify active, inactive and dirty documents through Undo/Redo before relaxing the guard.
- Compare D18-2's eight read-only vertical metrics with Font Info and decide whether to support export or writes. Verify integral `unitsPerEm` readback in the live host. Check optional metric clearing, changing name records, key-master fields and exact one-row metadata history.
- Check the printable-ASCII group-name limit, divergent both-sided classes, dependent-pair validation and global group loss across VFJ save/reopen. Keep explicit zero kerning distinct from absence.
- Verify installed kerning/editor integration and per-master write/history limits (fontlab/fl#8639 and fontlab/fl#8640). With Light current in a fresh Plum copy, check that the editor names Regular as the default target. Inspect noncurrent-master writes through Undo/Redo/reopen and preserve fractional values on every master before widening support.
- Qualify structured native feature and JSON-compatible packageLib writes through history and persistence. Retain lossless-source requirements and the arbitrary-text and binary/date refusals.

See [TODO.md](TODO.md) for individual checks.
