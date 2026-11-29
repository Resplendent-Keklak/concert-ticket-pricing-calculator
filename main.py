"""
Main loop: the heart of the concert ticket price calculator.

This module contains the program's main loop and wires the other
modules together: it loads the credentials sheet, shows the Login Menu
via :func:`auth.log_in`, and hands authenticated users (and guests) to
the View Documents Menu until they log out or quit.  Everything else —
classes, credential policies, documents, menus, pricing — lives in the
other modules and is imported here.
"""
# Once again, we didn't go over documentation styles, so I learned how
# to annotate using reStructuredText markup.
import shutil # performs high-level file operations and is imported
import sys # system functions and methods

import session # self-made module that serves as the global program state
from auth import log_in # the function to help the user log in
from documents import CredentialsSheet # the class of credentials sheet document
from menus import view_documents_menu # the function to view the documents


def load_credentials_sheet():
    """
    Load (and seed, on first run) the live credentials sheet.

    The program ships a default credentials sheet in ``Program Docs``;
    on the first run it is copied to ``credentials_sheet.csv`` and that
    working copy is used from then on.

    Returns:
        CredentialsSheet: The live credentials sheet document.
    """
    session.PROGRAM_DOCS_DIR.mkdir(parents=True, exist_ok=True) # gets a directory within the program docs directory
    live = session.PROGRAM_DOCS_DIR / session.CREDENTIALS_FILE # gets the live path
    default = session.PROGRAM_DOCS_DIR / session.DEFAULT_CREDENTIALS_FILE # gets the default path
    if not live.exists():
        if default.exists():
            shutil.copy(default, live) # makes the live path a copy of the default path if there is no live path
        else:
            sheet = CredentialsSheet(session.CREDENTIALS_FILE)
            sheet.add_user("admin", "Password1234!") # appends the admin user to the sheet
    return CredentialsSheet(session.CREDENTIALS_FILE) # the current session's credentials sheet


def main():
    """
    Run the program until the user quits or presses Ctrl + C or CMD + C.

    Returns:
        int: Process exit code (0 for a clean goodbye).
    """
    session.USERS_DIR.mkdir(parents=True, exist_ok=True)
    try:
        while True:
            session.reset()
            credentials_sheet = load_credentials_sheet()
            user = log_in(credentials_sheet)
            if user is None:
                break
            view_documents_menu(credentials_sheet)
            # Logging out falls through and returns to the Login Menu.
    except KeyboardInterrupt:
        print("\nProgram terminated by Ctrl + C or CMD + C. Goodbye!")
        return 0
    print("Program finished.")
    return 0


if __name__ == "__main__": # Runs anything in this block if run as a script
    sys.exit(main()) # Runs this program and then exits
