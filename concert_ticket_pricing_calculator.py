#!/usr/bin/env python3
"""
Concert Ticket Pricing Calculator: this file is the program entry point.

Run this file from a Terminal (``python concert_ticket_price_calculator.py``)
or open it with your Terminal app to start the Login Menu. All real work
is delegated to :func:`main.main`.
"""
# Qwen 3.8-Flash-Next partially generated this file. The shebang line at the top allows Linux users to run the file like `python3 ./concert_ticket_pricing_calculator.py` which is beneficial for efficiency. It doesn't do anything on Windows.
# The :func:`main:main` clause is helpful for Sphinx/reStructuredText markup in case a user likes that type of documentation style.

import sys
from main import main

if __name__ == "__main__": # Anything here runs only when this is run as a script, not when it's imported'
    sys.exit(main()) # main() runs the program, and when it returns an exit code of 0 the program exits by raising a SystemExit exception that does not get handled. The result is that the program stops and the user returns to their normal terminal
