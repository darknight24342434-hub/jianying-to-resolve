# jianying-to-resolve

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](pyproject.toml)
[![Dependencies: stdlib only](https://img.shields.io/badge/dependencies-stdlib%20only-brightgreen.svg)](pyproject.toml)

A read-only, offline parser for Jianying / CapCut desktop drafts. It reads a draft, works out what is actually in it, and writes a conversion package: a segment and track inventory, a media relink map, a missing-media report, the text as CSV and SRT, honest fidelity and validation reports, and a DaVinci Resolve Studio import script for later.

## What it does / why

Jianying and CapCut store an edit as JSON with absolute media paths on the machine that made it. Moving that edit to another editor, or even to another machine, means answering three questions: what is on the timeline, where did the media go, and what will not survive the trip. This answers all three offline, without opening either application.

It never modifies the draft. It reads multi-timeline `Timelines/<id>/template.json` (plus `Timelines/project.json` for timeline names and `timeline_layout.json` as an active-timeline hint), or falls back to standard single-timeline `draft_content.json` (with `draft_meta_info.json`), extracts timeline FPS and canvas dimensions, and writes everything it produces into a new timestamped folder under `--out`.

Each segment is classified into one of four honesty buckets:

| Classification | Meaning |
| --- | --- |
| `supported` | Video or audio whose media was relinked, with no effects to lose. Timing and media carry over. |
| `supported_basic_media` | Same, but the segment also has effects, a speed change, a transition, keyframes or a mask. Timing and media carry over; the rest is exported as metadata, not rebuilt. |
| `metadata_only` | Text, or a feature-only segment. Exported to CSV, SRT and Resolve markers; not visually rebuilt. |
| `unsupported` | The media could not be found. |

The point of the split is that the fidelity report tells you what you are losing *before* you rebuild, instead of after.

## Requirements

- Python 3.9 or newer. Standard library only.
- A Jianying or CapCut desktop draft folder (`Timelines/<id>/template.json` or `draft_content.json`).
- DaVinci Resolve **Studio** — only later, and only if you choose to run the generated import script. Nothing in the conversion step needs Resolve installed.

## Install

Run directly with zero dependencies:

```bash
git clone https://github.com/darknight24342434-hub/jianying-to-resolve.git
cd jianying-to-resolve
python jianying_to_resolve.py --help
```

Or install as a console command (`jianying-to-resolve`):

```bash
pip install .
jianying-to-resolve --help
```

## Usage

Inspect available timelines in a draft root first:

```bash
python jianying_to_resolve.py --draft-root "/path/to/My Draft" --list-timelines
```

Build a conversion package:

```powershell
python .\jianying_to_resolve.py `
  --draft-root     "F:\JianyingPro Drafts\My Draft" `
  --material-root  "D:\where\the\footage\lives" `
  --out            "D:\conversion output" `
  --job-name       "my_draft"
```

| Flag | Required | Meaning |
| --- | --- | --- |
| `--draft-root` | yes | A single draft folder, or a larger root to search for `Timelines/<id>/template.json` or `draft_content.json`. |
| `--material-root` | yes* | Where to search for the media by filename (exact match first, then case-insensitive fallback). *Not required with `--list-timelines`. |
| `--out` | yes* | Parent directory. A unique timestamped package folder is created inside it. *Not required with `--list-timelines`. |
| `--timeline-id` | no | Pick a specific `Timelines/<id>` folder. Without it, an active-timeline hint wins, otherwise the first one found is used and the report says so. |
| `--job-name` | no | Names the package and its files. Sanitised for use in filenames. |
| `--list-timelines` | no | Print discovered timelines as JSON without writing any files. |
| `--version` | no | Print tool version and exit. |

The command prints the full conversion summary as JSON on stdout and exits `0`. It exits `1` with `ERROR: ...` on stderr if the conversion could not be completed. A draft root containing no readable timeline is not an error — it produces a package whose reports say `no_valid_draft` and explain why.

## Output

One timestamped folder per run, containing:

| File | Contents |
| --- | --- |
| `jianying_<job>_segments.csv` | Every segment: track, clip index, material, in/out, timeline position, classification and why. |
| `jianying_<job>_track_inventory.csv` | One row per track: type, segment count, duration. |
| `jianying_<job>_relink_map.csv` | Each material's declared path, the path found under `--material-root`, and how it was matched. |
| `jianying_<job>_missing.csv` | Only the materials that could not be found. |
| `jianying_<job>_text_labels.csv` / `.srt` | All text segments, as a spreadsheet and as subtitles. |
| `source_template_<job>.json` | A verbatim copy of the source template, so the package is auditable on its own. |
| `conversion_summary_<job>.json` | Machine-readable summary: timeline info (FPS, resolution, duration), all counts, the file manifest. |
| `fidelity_report_<job>.md` | What carries over, what becomes metadata, what is lost. |
| `validation_report_<job>.md` | What the tool checked and what it could not decide. |
| `resolve_build_<job>.py` | A generated Resolve importer configured with the detected FPS and resolution. |
| `README_<job>.md` | How to use that particular package. |

**The generated `resolve_build_*.py` does not run itself.** Run it only after opening DaVinci Resolve Studio and enabling External scripting. It finds the Blackmagic scripting modules at the standard location for your platform; set `RESOLVE_SCRIPT_API` to point somewhere else.

## Testing

The test suite uses Python's standard `unittest` module with zero external dependencies:

```bash
python -m unittest discover -s tests -v
```

## Limitations

- **Honest scope:** It rebuilds timing, tracks, and relinked media. It does not rebuild Jianying's visual look.
- **Media matching is by filename** under `--material-root` (exact match first, case-insensitive fallback second). Renamed files are not found; duplicate filenames resolve to the first sorted match and are flagged in the relink map.
- **Effects, masks, tracking, speed curves, filters, stickers, transitions and text styling are exported as metadata only.** They appear in the CSVs and as Resolve markers; they are not recreated.
- **Text becomes plain text.** Font, size, colour, position, animation and templated captions are not carried across. The SRT is timing plus content, nothing else.
- **Encrypted drafts are not decrypted.** Plaintext JSON drafts (`template.json` / `draft_content.json`) are supported; encrypted binary drafts must be decrypted first.
- **The draft schema is undocumented and moves.** Jianying and CapCut change their JSON between versions; the parser is defensive about key names, and the validation report records anything unexpected.

## Changelog & Contributing

- See [CHANGELOG.md](CHANGELOG.md) for release history.
- See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines and test instructions.

## License

MIT. See [LICENSE](LICENSE).
