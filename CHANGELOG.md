# Changelog

All notable changes to `jianying-to-resolve` are documented in this file.

## [0.2.0] - 2026-12-15

### Added
- Support for standard single-timeline `draft_content.json` drafts (with `draft_meta_info.json` title lookup) in addition to multi-timeline `Timelines/<id>/template.json` drafts.
- Automatic extraction of timeline frame rate (`fps`) and canvas dimensions (`canvas_config.width` / `canvas_config.height`) from drafts into `conversion_summary_*.json` and the generated `resolve_build_*.py` importer.
- `--list-timelines` CLI flag to inspect discovered timelines as JSON without creating an output folder.
- `--version` CLI flag.
- Case-insensitive filename fallback (`case_insensitive_filename_search`) in `MediaResolver` for cross-platform macOS/Windows relinking.
- `pyproject.toml` packaging with a `jianying-to-resolve` console script entry point.
- Standard-library `unittest` suite (`tests/test_jianying_to_resolve.py`) covering discovery, relinking, SRT export, FPS/resolution extraction, and Resolve script AST validation.

### Fixed
- Preserved explicit `0` start/duration values in `get_timerange()` instead of treating `0` as falsy.
- Normalized generated Resolve `trackIndex` per media type (`video` / `audio`) so audio tracks do not inherit video track offsets.
- Prevented same-second output directory collisions in batch runs via `make_unique_package_dir()`.
- Fixed stale module filename reference in generated `resolve_build_*.py` docstring.

## [0.1.0] - 2026-08-23

### Added
- Initial public release of the offline, read-only Jianying / CapCut draft parser, media relinker, SRT/CSV exporter, fidelity/validation reports, and generated DaVinci Resolve Studio import script.
- Fixed the `conversion_support_for()` 2-tuple unpack bug for clean relinked media segments.
