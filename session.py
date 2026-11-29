"""
Program-wide session state.

This module is the single home for mutable global state: who is logged
in, whether the user should be treated as a guest (which triggers the
repeated "remember to save" reminders), and where that user's documents
live on disk. Every menu imports :mod:`session` rather than passing the
user around through every function call.
"""

from pathlib import Path # makes path-like objects and operates on them

#: Project root is the folder holding this file.
PROJECT_ROOT = Path(__file__).resolve().parent # gets the absolute path of the parent, i.e. the repo root

#: Program-wide documents (credentials sheet, sample data, ...).
PROGRAM_DOCS_DIR = PROJECT_ROOT / "Program Docs" # this is where all the major program documents are located and will not change

#: Canonical filename of the live credentials sheet.
CREDENTIALS_FILE = "credentials_sheet.csv" # this is where the credentials exist

#: Copy used to seed the live credentials sheet on first run.
DEFAULT_CREDENTIALS_FILE = "default_credentials_sheet.csv" # this is where the default credentials exist

#: Parent folder of every per-user document directory.
USERS_DIR = PROJECT_ROOT / "users" # this is where the user directories are located

#: The :class:`users.LoggedInUser` or :class:`users.Guest` currently
#: logged in, or ``None`` when at the Login Menu.
current_user = None

#: Global boolean; when True the program repeatedly reminds the user to
#: save their work (set for guests and for users who opt in).
is_guest = False

def reset():
    """Return the session to the logged-out state."""
    global current_user, is_guest
    current_user = None
    is_guest = False

def user_directory():
    """
    Return the directory holding the current user's documents.

    Returns:
        Path: The user's directory.  Guests get a shared ``guest``
        directory so their uploads survive until they save elsewhere.
    """
    if current_user is None:
        return None
    name = current_user.name.value
    directory = USERS_DIR / name
    directory.mkdir(parents=True, exist_ok=True)
    return directory
