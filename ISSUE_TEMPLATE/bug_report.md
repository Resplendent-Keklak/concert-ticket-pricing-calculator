---
[BUG] <!-- Bug name here -->
---

**Description**
<!-- One or two sentences: what broke, where, and since when (or "always"). -->

**To Reproduce**
The exact steps a maintainer can run on a clean machine: <!-- You can heavily customize these steps -->
1. Install: `pip install concert-ticket-pricing-calculator==1.0.0` (version is an example)
2. Run: `concert-ticket-pricing-calculator analyze examples/sample.csv --format json`
3. See error

**Expected vs Actual** <!-- You should rewrite these to match your situation -->
- Expected: valid JSON written to stdout.
- Actual: `KeyError: 'timestamp'` (full traceback below).

**Full Traceback**
```
Copy paste the entire traceback. Do not add screenshots.
```

**Environment** <!-- Paste command output, don't guess. -->
- OS and Version: <!-- Examples: Windows 11 23H2 / Ubuntu 22.04 / macOS 14.2 -->
- Python Version: <!-- output of `python --version` -->
- Package Version: <!-- output of `concert-ticket-pricing-calculator --version` -->
- Install Method: <!-- pip (PyPI) / pip (source) / conda / other -->

**Minimal Data to Reproduce**
<!-- Attach the smallest input file (or a public gist link) that still triggers it. -->

**Additional Context**
<!--
- Did this work in a previous version? Which?
- Anything unusual: non-ASCII paths, proxy/VPN, custom config file?
-->
