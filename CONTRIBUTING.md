# Contributing to Concert Ticket Pricing Calculator (CTPC)
Thank so much for you for your interest in contributing to CTPC!

## Before You Start
- Read and abide by our [Code of Conduct](CODE_OF_CONDUCT.md).
- Try to work on open issues first (if there are any) and only begin building anything if it isn't in an existing issue.
- If you found a typo, broken link, or other minor problem, there's no need to fix it through making a new issue. Otherwise, make a new issue if it doesn't already exist.

## Development Setup
Try setting up a Python virtual environment first before cloning (see how to do it in the [readme](README.md)). If you do not set one up first,
```bash
git clone https://github.com/Resplendent-Keklak/concert-ticket-pricing-calculator.git
cd https://github.com/Resplendent-Keklak/concert-ticket-pricing-calculator
python -m venv .venv && source .venv/bin/activate # If on Windows, .venv\Scripts\activate
pip install -e ".[dev]"
```
<!-- TO-DO: fix pyproject.toml so the ".[dev]" works in the last line -->
# Making Changes
- ___ALWAYS___ make a new branch from `main`; never commit directly to `main`: `git checkout -b your-new-branch-name`
- Please only make one major change per pull request.
- Add and update tests with every change if not a trivial fix.

## Code Style
- Python: we will likely use PEP 8, but we are currently __undecided__
- Naming: PEP 8 for everything (functions, variables, classes, constants, private, and name-mangled)
- Docstrings: __undecided__
- Type hints should always exist in public functions
<!-- TO-DO: decide -->

## Running Tests
```bash
pytest # unit tests
make check # continuous integration lint + tests + typecheck (what the configuration item runs)
```
<!-- TO-DO: fix whatever this is (I have no idea how to compose and use a makefile); integrate pytest -->

## Commit Messages
Always start a commit message (maximum 50 characters) with one of the following; if you are unsure of which is the best, start with `other:` (this should almost never be used):
| Commit Message Prefix | Purpose                                                                       |
|:---------------------:|:------------------------------------------------------------------------------|
| feat:                 | Introduce a feature that is considered user facing                            |
| fix:                  | Resolve (or attempt to resolve) a bug; it should increase the patch version   |
| docs:                 | Expand or revise documentation (readme, docstrings, comments, etc.)           |
| style:                | Make the code comply with a style                                             |
| refactor:             | Refactor (restructure code without external behavior)                         |
| perf:                 | Improve the performance of code                                               |
| test:                 | Add or correct tests with no change to production code                        |
| build:                | Build system or package dependencies                                          |
| ci:                   | continuous itegration and scripts (.github/workflows, actions)                |
| chore:                | Do something regular that is not any of the previous, e.g. gitignore, reverts |
| revert:               | Revert the previous commit (include the hash of that commit!)                 |
| hotfix:               | Urgent fix sent almost directly to a release branch                           |
| release:              | Increase the version                                                          |
| wip:                  | Make a change that should be finished before any merges occur                 |
| i18n:                 | Any changes related to internationalization or localization                   |
| a11y:                 | Any changes related to accessibility                                          |

One can also use prefixes as modifiers to other prefixes _if and only if they make sense_ such as if the documentation is being translated from English to a different language (`docs(i18n):`) or if a new feature is introduced to fix an urgent issue in other features (`feat(hotfix):`).

## Pull Requests
- Make sure the integration passes linting, testing before review.
- Fill out the [pull request (PR) template](contributing-templates/PR_TEMPLATE.md).
- The review of one of the lead contributors is required before merge; when approved, squash-merge.
<!-- TO-DO: PR template -->

## Reporting Bugs
Use the [bug report issue template](contributing-templates/BUG_ISSUE_TEMPLATE.md) when writing about your issue.
<!-- Could include
- Operating system and version
- Python version
- Full traceback
- Reproduction
-->
If you take issue with documentation, open an issue with the [documentation issue template](contributing-templates/DOCS_ISSUE_TEMPLATE.md). Keep in mind that the lead contributors are unable to offer bug bounties.
<!-- TO-DO: write the bug and docs issue templates -->

## Reporting Security Issues
Email one of the lead contributors using the emails attached to their profiles. Do not open an issue publicly. Lead contributors will not issue security bounties.

## Need Help?
First, try pinging one of the lead contributors on the issue. If they are unavailable, open a discussion. If they orphaned the package or are not responding at all, open an issue using the [support template](contributing-templates/SUPPORT_TEMPLATE.md) so it becomes a true issue.

If the question is specifically due to documentation, or if you take issue with the documentation, use the aforementioned documentation issue template.
