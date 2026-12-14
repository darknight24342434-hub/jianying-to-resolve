# Contributing to jianying-to-resolve

Contributions, bug reports, and sanitized draft schema samples are welcome.

## Guiding Principles

1. **Read-only by design**: Never modify source Jianying/CapCut draft folders. All generated files belong under `--out`.
2. **Honest fidelity reporting**: If a Jianying/CapCut feature (effects, masks, speed curves, styled captions) cannot be rebuilt reliably in DaVinci Resolve, classify it honestly and export metadata rather than failing silently.
3. **Standard library only**: Keep core `jianying_to_resolve.py` dependency-free so editors can run it on Python 3.9+ without virtual environments.

## Running Tests

```bash
python -m unittest discover -s tests -v
```

## Submitting a Pull Request

1. Fork the repository and create a topic branch.
2. Add or update unit tests in `tests/test_jianying_to_resolve.py` for any schema change or bug fix.
3. Make sure you do **not** commit real footage, private paths, or copyrighted transcripts in test fixtures — use minimal synthetic JSON fixtures.
4. Confirm `python -m unittest discover -s tests -v` passes before opening the PR.
