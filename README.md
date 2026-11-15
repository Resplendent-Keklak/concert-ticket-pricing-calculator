<!-- TO DO: we need to add [shields](shields.io) here
[![Build status]()]() [![Release status]()]() [![License]()]() [![Coverage status]()]()
-->

# Concert Ticket Pricing Calculator (CTPC)

<!-- TO DO: add a preview GIF here; it should be about 3 seconds long and show how the code operates -->

## Overview
CTPC is a command line interface (CLI)-only concert venue management simulator that calculates ideal prices for each seat per concert based on internal concert venue documents. It also has the capacity to manage pricing suggestion differences with performers locked to certain pricing contractors.

## Features
<!-- TO DO: provide more details here -->

## Prerequisites
- Python _floor_+ (check with `python --version`; _not_ declared in `pyproject.toml`; tested on _range here_)
- Windows 11, Linux (glibc _version_+; tested on Fedora 44+), macOS _version_
- Git (check with `git --version`; for cloning / `pip install git+...`)
- C compiler if you install from source _(add details)_
<!-- TO DO: fix italicized contents and provide details here; make pyproject.toml -->

## Setup
We do not offer Makefiles, build scripts, or compiled extensions at this time. Once we have a Releases page, you can go there for further installation instructions beyond this readme.

We highly recommend running CTPC in an isolated Python 3 environment first. No other projects should run in this environment. Do not trust this package to run outside of a virtual environment since for some of us this is our first public-facing package.
```bash
python -m venv environment-for-ctpc
```
### Step for Windows 11
After starting the virtual environment, open PowerShell and run:
```bash
environment-for-ctpc\Scripts\Activate.ps1
```
### Step for Linux
After starting the virtual environment, open your preferred terminal application and run:
```bash
source myenv/bin/activate
```
### Afterward
Then either install through `pip` directly:
```bash
pip install git+https://github.com/Resplendent-Keklak/concert-ticket-pricing-calculator.git
```
...or clone and install:
```bash
git clone https://github.com/Resplendent-Keklak/concert-ticket-pricing-calculator.git
```
...and move to the repo directory:
```bash
cd concert-ticket-pricing-calculator
```
## Configuration
At this time, there are no options for configuration.
<!-- TO DO: provide details here -->

## Running CTPC
First, verify the version of CPTC:
```bash
concert-ticket-pricing-calculator --version
# the version you're expecting should appear here

concert-ticket-pricing-calculator --help
```
### Quick Example
_To be written._
<!-- TO DO: provide details here -->

### Common Usage
_To be written._
<!-- TO DO: provide details here -->

### Using Your Own Data
CSV, TSV, XLSX, and TXT should be UTF-8 encoded with headers exactly as described in the example.
<!-- TO DO: provide details here -->

## Troubleshooting
_To be written as we encounter more issues._
<!-- TO DO: provide details here -->

## Contributing
Contributors shall refer to the mandatory [Contributing Guidelines](CONTRIBUTING.md).

<!-- TO DO: Make Contributing Guidelines -->

### Original Contributors

| Name                                                        | Role               |
|:-----------------------------------------------------------:|:------------------:|
| [Keklak, Erica](https://github.com/Resplendent-Keklak)      | Project Manager    |
| [Mendez, Stephanie](https://github.com/stephaniemmendez18)  | Lead Code Reviewer |
| [Menguverdi, Zeynep](https://github.com/zmenguverdi)        | Lead Programmer    |

### Additional Assistance
None at this time.
<!-- TO DO: add names linked with GitHub usernames of people who contributed -->

## AI Statement
As required by the New Jersey Institute of Technology CS100: Roadmap to Computing course, generative artificial intelligence (AI) must be involved in some way in all roadmap projects; CTPC is one of these roadmap projects. So far, the following contributors and models had an impact on the project:

| Model | Developer | How Used | By Whom |
|-------|:---------:|----------|:-------:|
| Qwen3.8-Flash-Next | Alibaba Cloud | Project scope checking, refactoring | Erica Keklak |
| Claude Code | Anthropic | Coding assistance only when stuck | Zeynep Menguverdi |
| Claude Chat | Anthropic | General project assistance not involving programming | Zeynep Menguverdi |
| ChatGPT (exact model unspecified) | OpenAI | Project scope checking, program debugging | Stephanie Mendez |

<!-- TO DO: finish the table here and add names of users -->

Contributors are required to include their usage of generative AI as stated in our [Contributing Guidelines](CONTRIBUTING.md).

## License
This project is only available under the GNU Affero General Public License v3.0 (AGPL-3.0-only). Please view our [LICENSE](LICENSE) file for the license details.
