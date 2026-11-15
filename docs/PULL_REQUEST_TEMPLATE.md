## Description

What does this PR change, and why? Link the issue it addresses (`Fixes #123`).

## Type of change

- [ ] Bug fix (non-breaking; `fix:`)
- [ ] New feature (non-breaking; `feat:`)
- [ ] Breaking change (fix/feature altering existing behavior; `!` / `BREAKING CHANGE:`)
- [ ] Documentation only
- [ ] Refactor / build / CI (no behavior change)

## How has this been tested?

- [ ] `make check` passes locally (lint + tests + typecheck)
- [ ] Added/updated tests covering the change: `pytest tests/test_<feature>.py`
- [ ] Manual verification steps:
  1. Run `concert-ticket-pricing-calculator analyze examples/sample.csv`
  2. Confirm output matches `examples/expected.json`

## Checklist

- [ ] My code follows the style of this project (`ruff check .` clean)
- [ ] My commits use Conventional Commits (`feat:`/`fix:`/...)
- [ ] I updated docstrings (Google style) and docs where behavior changed
- [ ] New/changed public functions have type hints
- [ ] CI is green before requesting review
- [ ] No secrets, debug prints, or commented-out code in the diff

## Screenshots / output (if applicable)
For CLI/TUI/plot changes, paste before/after or the new output.
