"""
Authentication: the Login Menu flow, sign-up, and password resets.

The entry point is :func:`log_in`, which shows the Login Menu and walks
the user through logging in, entering as a guest, or signing up, exactly
as described in the Intended User Experience document: up to three bad
identifier attempts before the sign-up prompt, up to three bad password
attempts before the account locks (admin cannot be locked out), and an
email-verified password reset on the way.
"""
import re, session
from credentials import Credential, EmailAddress, Password, Username
from helpers import ask, banner, confirm
from users import Guest, LoggedInUser

MAX_IDENTIFIER_ATTEMPTS = 3 # I set them both to three to make an ad-hoc abuse filter
MAX_PASSWORD_ATTEMPTS = 3

#: Strings that are recognizably meant to be usernames (Latin letters,
#: digits, underscores) and should therefore get specific username-policy
#: feedback rather than the generic "neither" message.
USERNAME_LIKE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")

def check_username(username, sheet):
    """
    Report whether a string is a policy-valid registered username.

    Args:
        username (str): Candidate username.
        sheet (CredentialsSheet): The live credentials sheet.

    Returns:
        bool: True when valid and present in the sheet.
    """
    if not Credential.looks_like_username(username, verbose=False):
        return False
    return sheet.row_for(username=username) is not None

def _looks_like_email(value):
    """
    Cheap test for "did they type an email at all". Email guidelines are usually very weird, so we gave up on trying to test for everything's individual validity (i.e. name, domain, TLD, etc.)

    Args:
        value (str): Candidate identifier.

    Returns:
        bool: True when the string contains an ``@``.
    """
    return "@" in value # "if there's an at symbol, it's an email address" - us /sar

def _resolve_identifier(identifier, sheet):
    """
    Turn a typed username-or-email into (username, failure_reason).

    Implements the Login Menu's a/b/c cases: username shape → policy
    check; email shape → membership check; neither → rejection.
    We decided to avoid making custom errors because this is probably
    less intensive than making custom error classes.

    Args:
        identifier (str): What the user typed.
        sheet (CredentialsSheet): The live credentials sheet.

    Returns:
        tuple: ``(username or None, reason or None)``.
    """
    if _looks_like_email(identifier):
        if not Credential.looks_like_email(identifier):
            return None, "that does not follow the email policy"
        row = sheet.row_for(email=identifier)
        if row is None:
            return None, ("no account uses that email address; you can "
                          "sign up with s")
        return str(row["username"]), None
    if USERNAME_LIKE.match(identifier):
        if not Credential.looks_like_username(identifier, verbose=True):
            # The specific policy failure was already printed.
            return None, None
        row = sheet.row_for(username=identifier)
        if row is None:
            return None, "no account has that username; you can sign up with s"
        return identifier, None
    return None, ("that looks like neither a username nor an email "
                  "address")

def _locked(row):
    """
    Report whether a credentials row is locked out.

    Args:
        row (dict): A credentials sheet row.

    Returns:
        bool: True when the account is locked, False when available to log in.
    """
    reason = str(row.get("why_locked_out", "") or "")
    return reason != "" and str(row["username"]) != "admin"


def reset_password(sheet, username):
    """
    Verify the user's email, then set and save a new password.

    Args:
        sheet (CredentialsSheet): The live credentials sheet.
        username (str): Account whose password is being reset.

    Returns:
        bool: True when the password was changed and saved.
    """
    row = sheet.row_for(username=username)
    if row is None:
        print("  x No such account.")
        return False
    email = ask("Enter the email address associated with the account: ")
    if not Credential.looks_like_email(email):
        print("  x That is not a valid email address.")
        return False
    if str(row.get("email_address", "") or "") != email:
        print("  x That email address is not associated with the account.")
        return False
    return set_new_password(sheet, username)


def set_new_password(sheet, username):
    """
    Prompt for a policy-valid, confirmed new password and save it.

    Args:
        sheet (CredentialsSheet): The live credentials sheet.
        username (str): Account being changed.

    Returns:
        bool: True when saved.
    """
    while True:
        first = ask("Enter your new password (case sensitive): ")
        if first.lower() == "q":
            return False
        if not Credential.looks_like_password(first):
            continue
        second = ask("Confirm the new password exactly: ")
        if Credential.passwords_match(first, second):
            return sheet.set_password(username, first)


def _password_phase(username, sheet, gave_username):
    """
    Ask for the password with three attempts and lockout handling.

    Args:
        username (str): The resolved account username.
        sheet (CredentialsSheet): The live credentials sheet.
        gave_username (bool): Whether the identifier was a username
            (enables the email-verified password reset).

    Returns:
        str: ``"ok"``, ``"failed"``, ``"menu"`` (back to Login Menu), or
        ``"quit"``.
    """
    row = sheet.row_for(username=username)
    attempts = 0
    while attempts < MAX_PASSWORD_ATTEMPTS:
        entered = ask("Enter your password (case sensitive): ")
        if entered.lower() == "q":
            return "menu"
        if entered == str(row["password"]):
            print(f"Welcome back, {username}! You are logged in.")
            return "ok"
        attempts += 1
        print(f"  x Wrong password ({attempts}/{MAX_PASSWORD_ATTEMPTS}).")
        if attempts >= MAX_PASSWORD_ATTEMPTS:
            break
        if confirm("Try again? (y/n): "):
            continue
        if gave_username and confirm(
                "Reset your password with your email? (y/n): "):
            if reset_password(sheet, username):
                print("Password reset — log in with the new password.")
        return "menu"
    if username == "admin":
        print("  x The admin account can never be locked out; "
              "re-enter your password from the Login Menu.")
        return "menu"
    sheet.lock_user(username, "too many attempts")
    print(f"  x Account '{username}' is now locked. Ask the admin user to "
          "unlock it.")
    return "menu"

def sign_up(sheet):
    """
    Walk a newcomer through the Create New Account Menu.

    Collects a unique, policy-valid, non-offensive username; a confirmed
    policy-valid password; and an optional, optional-unique email.  Saves
    the new row to the credentials sheet and creates the user folder.

    Args:
        sheet (CredentialsSheet): The live credentials sheet.

    Returns:
        bool: True when the account was created; False if backed out.
    """
    banner("Create New Account Menu")
    while True:
        username = ask("Set a new username (q to cancel): ")
        if username.lower() == "q":
            return False
        if not Credential.looks_like_username(username, sheet=sheet):
            continue
        break
    while True:
        password = ask("Set a new password (q to cancel): ")
        if password.lower() == "q":
            return False
        if not Credential.looks_like_password(password):
            continue
        confirm_password = ask("Re-enter the password exactly to confirm: ")
        if Credential.passwords_match(password, confirm_password):
            break
    email = ""
    while True:
        email = ask("Set an email address — encouraged but optional "
                    "(Enter to skip, q to cancel): ")
        if email.lower() == "q":
            return False
        if email == "":
            break
        if Credential.looks_like_email(email) \
                and not sheet.email_taken(email):
            break
        if sheet.email_taken(email):
            print('  x That email is already used by another account.')
    if sheet.add_user(username, password, email):
        directory = session.USERS_DIR / username
        directory.mkdir(parents=True, exist_ok=True)
        print(f"Account '{username}' created. Your document folder is "
              f"users/{username}/. Please log in again to begin working.")
        return True
    print("  x The account could not be saved.")
    return False


def log_in(credentials_sheet):
    """
    Show the Login Menu and pass the user through login steps.

    Args:
        credentials_sheet (CredentialsSheet): The live credentials sheet.

    Returns:
        User or None: A :class:`~users.LoggedInUser` or
        :class:`~users.Guest`, or None when the user quit.
    """
    while True:
        banner("Login Menu")
        user_choice = ask(
            "Would you prefer to log in, enter as a guest, or sign up?\n"
            "Enter g to enter as a guest\n"
            "Enter s to sign up\n"
            "Enter q to quit\n"
            "Enter your username if you are registered: ")
        lowered = user_choice.lower()
        if lowered == "g":
            guest = Guest()
            session.current_user = guest
            session.is_guest = True
            print("Entering as guest: you have no documents yet and will be "
                  "reminded to save your work.")
            return guest
        if lowered == "s":
            sign_up(credentials_sheet)
            continue
        if lowered == "q":
            print("Goodbye!")
            return None
        if not credentials_sheet.check(verbose=True):
            print("Internal credential records did not pass the check. "
                  "Entering as guest...")
            guest = Guest()
            session.current_user = guest
            session.is_guest = True
            return guest
        username, reason = _resolve_identifier(user_choice, credentials_sheet)
        if username is None:
            print(f"  x {reason}.")
            continue
        row = credentials_sheet.row_for(username=username)
        if _locked(row):
            print(f"  x Account '{username}' is locked "
                  f"({row['why_locked_out']}, "
                  f"{row['locked_out_date']}). Ask the admin to unlock it.")
            continue
        outcome = _password_phase(username, credentials_sheet,
                                  not _looks_like_email(user_choice))
        if outcome == "ok":
            credentials_sheet.touch_login(username)
            privilege = "admin" if username == "admin" else "normal"
            email_value = str(row.get("email_address", "") or "")
            user = LoggedInUser(
                Username(username, privilege),
                EmailAddress(email_value) if email_value else None,
                Password(str(row["password"])))
            session.current_user = user
            session.is_guest = str(row.get("treat_as_guest", "")).\
                strip().lower() in ("true", "1")
            return user
    return None
