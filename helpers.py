"""
Small input/output helpers shared by the menus.

Every menu drives the terminal through these functions so prompts,
yes/no confirmations, numeric entry, and the "remember to save" guest
reminders behave identically program-wide.
"""

import sys, session
from documents import markdown_table

def ask(prompt):
    """
    Prompt the user and return their stripped answer.

    Args:
        prompt (str): Text shown to the user.

    Returns:
        str: The stripped input ("" when input is exhausted/EOF).
    """
    try:
        return input(prompt).strip()
    except EOFError: # end of file errors are common
        # Stdin exhausted (Ctrl+D / piped script ended): behave like the
        # documented Ctrl + C quit instead of looping on empty answers.
        print() # blank line looks nicer
        raise KeyboardInterrupt

def ask_choice(prompt, valid):
    """
    Prompt until the user enters one of the valid options.

    Args:
        prompt (str): Text shown to the user.
        valid (iterable): Accepted answers, compared case-insensitively.

    Returns:
        str: The chosen option in lower case, or ``"q"`` to back out.
    """
    valid = {v.lower() for v in valid}
    while True:
        answer = ask(prompt).lower()
        if answer == "q" or answer in valid:
            return answer
        print(f"  x Please choose one of: {', '.join(sorted(valid))} "
              "(or q to go back).")

def confirm(prompt):
    """
    Ask a yes/no question and keep asking until answered.

    Args:
        prompt (str): Text shown to the user.

    Returns:
        bool: True for y/yes, False for n/no.
    """
    while True:
        answer = ask(prompt).lower()
        if answer in ("y", "yes"):
            return True
        if answer in ("n", "no"):
            return False
        if answer == "q":
            return False
        print("  x Please answer y or n.")

def ask_float(prompt, minimum=None, maximum=None):
    """
    Prompt until the user enters a number in range.

    Args:
        prompt (str): Text shown to the user.
        minimum (float, optional): Lowest accepted value.
        maximum (float, optional): Highest accepted value.

    Returns:
        float or None: The number, or None when the user backs out.
    """
    while True:
        answer = ask(prompt)
        if answer.lower() == "q":
            return None
       try:
            cleaned = (answer.replace("$", "").replace(",", "")
                       .replace("_", ""))
            value = float(cleaned)
        except ValueError:
            print("  x Please enter a number (or q to go back).")
            continue
        if not math.isfinite(value):
            print("  x The number must be finite (nan/inf are not "
                  "allowed).")
            continue
        if minimum is not None and value < minimum:
            print(f"  x Value must be at least {minimum}.")
            continue
        if maximum is not None and value > maximum:
            print(f"  x Value must be at most {maximum}.")
            continue
        return value

def ask_int(prompt, minimum=None, maximum=None):
    """
    Prompt until the user enters an integer in range.

    Args:
        prompt (str): Text shown to the user.
        minimum (int, optional): Lowest accepted value.
        maximum (int, optional): Highest accepted value.

    Returns:
        int or None: The integer, or None when the user backs out.
    """
    while True:
        value = ask_float(prompt, minimum, maximum)
        if value is None:
            return None
        if value != int(value):
            print("  x Please enter a whole number.")
            continue
        return int(value)

def print_table(df, title=None):
    """
    Print a DataFrame (or Document) as a markdown/ASCII table.

    Args:
        df (pandas.DataFrame): Table to display.
        title (str, optional): Heading printed above the table.
    """
    if title:
        print(f"\n{title}")
    print(markdown_table(df))
    sys.stdout.flush()

def banner(text):
    """
    Print a menu title in a readable box.

    Args:
        text (str): Menu name.
    """
    line = "=" * max(len(text) + 4, 20)
    print(f"\n{line}\n  {text}\n{line}")

def guest_reminder(action="edited a document"):
    """
    Remind guest-mode users to save their work, when applicable.

    Args:
        action (str): What the user just did, used in the reminder.
    """
    if session.is_guest:
        print(f"  * REMINDER: you {action} as a guest — your session is "
              "not backed up, so please save your work often.")

def quit_or_choice(prompt, valid):
    """
    Ask for a menu choice; 'q' means go back to the previous menu.

    Args:
        prompt (str): Text shown to the user.
        valid (iterable): Accepted answers.

    Returns:
        str: The lower-cased choice or ``"q"``.
    """
    return ask_choice(prompt, valid)
