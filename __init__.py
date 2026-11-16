# NOTE TO INSTRUCTOR
# We know that this was not necessarily taught in class, but we learned that it
# is a good idea to include this file in the repository anyway. This file
# declares the folder as a regular Python package and allegedly assists in
# improving the speed of importing it on other modules.

"""A comprehensive CLI-only concert venue management simulator that calculates ideal prices for each seat per concert based on internal concert venue documents. It also has the capacity to manage pricing suggestion differences with performers locked to certain pricing contractors."""

from __future__ import annotations # allegedly needs to be placed in between the docstring and all other code in this file
# the `from __future__...` line above allegedly adds language features that work only at runtime; this is useful for packages like `annotations` and others that need to work as soon as a function is defined; the `generator_stop` function is default as of Python 3.7 and need not be imported. Other "useful" features like `division` and `print_function` are no longer necessary in Python 3

__version__ = "1.0.0" # will update with every release
__author__ = "Erica Keklak, Stephanie Mendez, and Zeynep Menguverdi"

# more import statements

# __all__ = [] # A list of strings containing the names of each imported module, class, function, member, etc.

# package-level setup

# We do not have much code within this file, so we may not be importing
# anything directly into it. We do not see any need for other package-level
# variables, functions, classes, documentation, metadata, etc.
