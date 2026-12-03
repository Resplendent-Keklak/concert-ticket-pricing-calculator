"""
Every interactive menu in the program.

Account menus (preferences, change email/password, delete user, admin
user management) and document menus (view, upload, create, delete,
rename, edit, conflict checks) live here, plus the pricing menus that
drive :mod:`pricing` (set seat/section prices and the four negotiation
flavors).  Each menu returns to the one that called it on ``q``.
"""
import random, re, shutil, auth, helpers, pricing, session
import pandas as pd
from checks import run_all_checks
from credentials import Credential, EmailAddress
from documents import (
    AcceptedCreditCardFeesSheet,
    EventCashFlow,
    EventSchedule,
    PerformerDatabase,
    PricingContractorFeeTable,
    SeatSheet,
    VenueDescription,
    classify,
    make_document,
)
from policies import ADMIN_USERNAME, DEFAULT_SEAT_PRICE, OFFENSIVE_PATTERNS
from users import Directory
from world import build_world

#: The user-specific document types offered by the Create/Upload menus.
DOCUMENT_TYPES = [
    ("1", "Venue Description", VenueDescription),
    ("2", "Seat Sheet", SeatSheet),
    ("3", "Event Schedule", EventSchedule),
    ("4", "Performer Database", PerformerDatabase),
    ("5", "Event Cash Flow", EventCashFlow),
    ("6", "Pricing Contractor Fee Table", PricingContractorFeeTable),
    ("7", "Accepted Credit Card Fees Sheet", AcceptedCreditCardFeesSheet),
]

def _is_appropriate(title):
    """
    Check a file title against the offensiveness patterns.

    Args:
        title (str): Proposed file name.

    Returns:
        bool: True when nothing offensive matches.
    """
    for pattern in OFFENSIVE_PATTERNS:
        if pattern.search(title):
            print(f'  x The title "{title}" matches an offensive term; '
                  "choose another.")
            return False
    return True

def _is_safe_name(name, directory):
    """Reject names containing path separators or escaping the directory.

    Args:
        name (str): Proposed file name.
        directory (Directory): The user's directory.

    Returns:
        bool: True when the name resolves to a plain file inside it.
    """
    if ("/" in name or "\\" in name or name in ("", ".", "..")
            or name.startswith(".")):
        print("  x A file name cannot contain '/' or '\\', and cannot be "
              "hidden or '.'/'..'.")
        return False
    target = (directory.path / name).resolve()
    if target.parent != directory.path.resolve():
        print("  x That name would save outside your user directory.")
        return False
    return True

# ---------------------------------------------------------------------------
# Account menus
# ---------------------------------------------------------------------------

def preferences_menu(sheet):
    """
    Show the Preferences Menu for the logged-in user.

    Args:
        sheet (CredentialsSheet): The live credentials sheet.

    Returns:
        str: ``"logout"`` when the user chose to log out, else ``"back"``.
    """
    user = session.current_user
    while True:
        helpers.banner("Preferences Menu")
        if user.name.is_guest():
            print("  Guests have no preferences to change; upload documents "
                  "instead.")
            return "back"
        choice = helpers.ask_choice(
            "Choose:\n  t  toggle being treated like a guest (save "
            "reminders)\n  e  change/add email address\n  p  change "
            "password\n  d  delete my account\n  q  back to View Documents: ",
            ["t", "e", "p", "d", "q"])
        if choice == "q":
            return "back"
        if choice == "t":
            session.is_guest = not session.is_guest
            sheet.set_treat_as_guest(str(user.name), session.is_guest)
            state = "on" if session.is_guest else "off"
            print(f"  Save reminders are now {state}.")
            helpers.guest_reminder("turned on guest-mode reminders")
        elif choice == "e":
            change_email_menu(sheet)
        elif choice == "p":
            print("Change your password (must follow the password policy).")
            auth.set_new_password(sheet, str(user.name))
        elif choice == "d":
            if delete_own_user_menu(sheet):
                return "logout"

def change_email_menu(sheet):
    """
    Add or change the logged-in user's email address.

    Args:
        sheet (CredentialsSheet): The live credentials sheet.
    """
    user = session.current_user
    helpers.banner("Change Email Address Menu")
    current = str(user.email) if user.has_email() else ""
    if current:
        print(f"  We have a valid email on file: {current} (confirmed).")
        old = helpers.ask("Enter the old email address to continue "
                          "(q to cancel): ")
        if old.lower() == "q" or old != current:
            print("  x Wrong old email; returning to Preferences.")
            return
    else:
        print("  We do not have a confirmed email address on file.")
    while True:
        new_email = helpers.ask("Enter your new email address "
                                "(q to cancel): ")
        if new_email.lower() == "q":
            return
        if not Credential.looks_like_email(new_email):
            continue
        if sheet.email_taken(new_email, exclude=str(user.name)):
            print("  x That email address belongs to another account.")
            continue
        break
    code = f"{random.randint(0, 999999):06d}"
    print(f"  (Demo delivery) Your confirmation code is {code}.")
    entered = helpers.ask("Enter the confirmation code: ")
    if entered == code:
        user.email = EmailAddress(new_email)
        sheet.set_email(str(user.name), new_email)
        print("  Email address confirmed and saved.")
    else:
        print("  x Wrong code — the email address was not saved.")

def delete_own_user_menu(sheet):
    """
    Run the Delete Own User flow with password and double confirm.

    Args:
        sheet (CredentialsSheet): The live credentials sheet.

    Returns:
        bool: True when the account was deleted (and logout should
        happen); False when cancelled.
    """
    user = session.current_user
    helpers.banner("Delete Own User Menu")
    if user.name.is_admin():
        print("  x The admin account cannot delete itself.")
        return False
    password = helpers.ask("Enter your password to delete your account: ")
    if password != str(user.password):
        print("  x Wrong password; deletion cancelled.")
        return False
    if not helpers.confirm("Are you sure? (y/n): "):
        return False
    if not helpers.confirm("Are you sure you're sure? (y/n): "):
        return False
    sheet.lock_user(str(user.name), "account deletion")
    print(f"Account '{user.name}' is locked for deletion and you are now "
          "logged out. The 'admin' user must fully delete the account.")
    session.reset()
    return True

def manage_users_menu(sheet):
    """
    Show the admin-only Manage Users Menu.

    Args:
        sheet (CredentialsSheet): The live credentials sheet.
    """
    while True:
        helpers.banner("Manage Users Menu (admin)")
        choice = helpers.ask_choice(
            "Choose:\n  v  view all users in database order\n  l  view "
            "locked-out users only\n  s  search usernames/emails by regular "
            "expression\n  u  unlock a user\n  p  change a user's "
            "password\n  d  delete a user\n  q  back to View Documents: ",
            ["v", "l", "s", "u", "p", "d", "q"])
        if choice == "q":
            return
        if choice in ("v", "l"):
            frame = sheet
            if choice == "l":
                locked = [r for _, r in sheet.iterrows()
                          if str(r.get("why_locked_out", "")) != ""]
                frame = sheet[sheet["username"].isin(
                    [str(r["username"]) for r in locked])]
            columns = ["username", "email_address", "treat_as_guest",
                       "last_login_date", "locked_out_date",
                       "why_locked_out"]
            helpers.print_table(frame[columns],
                                "Users" if choice == "v"
                                else "Locked-out users")
        elif choice == "s":
            pattern = helpers.ask("Enter a regular-expression pattern: ")
            try:
                re.compile(pattern, re.IGNORECASE)
            except re.error as error:
                print(f"  x Invalid pattern: {error}")
                continue
            matches = sheet[sheet["username"].astype(str).str.contains(
                pattern, na=False)
                | sheet["email_address"].astype(str).str.contains(
                    pattern, na=False)]
            helpers.print_table(matches[["username", "email_address"]],
                                f"Users matching /{pattern}/")
        elif choice == "u":
            unlock_user_menu(sheet)
        elif choice == "p":
            username = helpers.ask("Which username? ")
            if sheet.row_for(username=username) is None:
                print("  x No such user.")
            else:
                print(f"Changing password for '{username}' on their behalf.")
                auth.set_new_password(sheet, username)
        elif choice == "d":
            delete_other_user_menu(sheet)

def _user_detail(sheet, username):
    """
    Print one user's lockout time and account details.

    Args:
        sheet (CredentialsSheet): The live credentials sheet.
        username (str): User to describe.
    """
    row = sheet.row_for(username=username)
    if row is None:
        return # return nothing, otherwise print everything below
    print(f"  username:        {row['username']}")
    print(f"  email:           {row['email_address'] or '(none)'}")
    print(f"  created:         {row['creation_date']}")
    print(f"  last login:      {row['last_login_date']}")
    print(f"  locked out at:   {row['locked_out_date'] or '(not locked)'}")
    print(f"  why locked out:  {row['why_locked_out'] or '(not locked)'}")

def unlock_user_menu(sheet):
    """
    Admin menu to unlock one locked-out user.

    Args:
        sheet (CredentialsSheet): The live credentials sheet.
    """
    helpers.banner("Unlock User Menu")
    locked = [str(r["username"]) for _, r in sheet.iterrows()
              if str(r.get("why_locked_out", "")) != ""]
    if not locked:
        print("  No accounts are locked out.")
        return
    print("  Locked users: " + ", ".join(locked))
    username = helpers.ask("Which user do you want to review? ")
    if username not in locked:
        print("  x That user is not locked out.")
        return
    _user_detail(sheet, username)
    if helpers.confirm(f"Unlock '{username}'? (y/n): "):
        sheet.unlock_user(username)
        print(f"  '{username}' has been unlocked.")
    else:
        print(f"  '{username}' remains locked.")

def delete_other_user_menu(sheet):
    """
    Admin menu to fully delete another user and their directory.

    Args:
        sheet (CredentialsSheet): The live credentials sheet.
    """
    helpers.banner("Delete Other User Menu")
    username = helpers.ask("Which username should be fully deleted? ")
    if username == ADMIN_USERNAME:
        print("  x The admin account cannot be deleted.")
        return
    if sheet.row_for(username=username) is None:
        print("  x No such user.")
        return
    directory = session.USERS_DIR / username
    print(f"  Documents in {directory}:")
    if directory.exists():
        for path in sorted(directory.iterdir()):
            print(f"    {directory.name}/{path.name}")
    else:
        print("    (no user directory yet)")
    if not helpers.confirm(f"Delete user '{username}' and their directory? "
                           "(y/n): "):
        return
    if not helpers.confirm("Are you sure you're sure? This cannot be undone "
                           "(y/n): "):
        return
    sheet.delete_user(username)
    if directory.exists():
        shutil.rmtree(directory)
    print(f"  User '{username}' removed from the Credential Spreadsheet "
          "and their directory deleted.")

# ---------------------------------------------------------------------------
# Document menus
# ---------------------------------------------------------------------------

def _dashboard():
    """Print the upcoming-events dashboard for the View Documents Menu."""
    user = session.current_user
    if user is None:
        return
    directory = Directory(user)
    world = build_world(directory)
    events = world["events"]
    if not events:
        print("\nUpcoming events: none found — upload or create an Event "
              "Schedule.")
        return
    rows = [{"event": e.name, "venue": str(e.venue), "type": e.category,
             "start": e.start, "needs_prices":
             "set prices" if _section_prices_unset(world["seat_doc"])
             else "priced"}
            for e in events]
    helpers.print_table(pd.DataFrame(rows), "Upcoming events and offerings "
                        "to set prices")

def _section_prices_unset(seat_doc):
    """
    Report whether the seat sheet still holds unpriced (sentinel) seats.

    Args:
        seat_doc (SeatSheet): The user's seat sheet, if any.

    Returns:
        bool: True when there is no sheet, no price column, or any seat
        still at the $999,999.99 default.
    """
    if seat_doc is None or len(seat_doc) == 0:
        return True
    if "price" not in seat_doc.columns:
        return True
    for _, row in seat_doc.iterrows():
        try:
            price = float(row["price"])
        except (TypeError, ValueError):
            return True
        if price >= DEFAULT_SEAT_PRICE:
            return True
    return False

def view_documents_menu(sheet):
    """
    Show the View Documents Menu: the main hub after login.

    Args:
        sheet (CredentialsSheet): The live credentials sheet.

    Returns:
        str: ``"logout"`` when the user logged out, else ``"quit"``.
    """
    user = session.current_user
    while True:
        helpers.banner(f"View Documents Menu — {user.name}")
        directory = Directory(user)
        if directory.documents:
            rows = [{"name": name, "category": classify(name)}
                    for name in directory.documents]
            helpers.print_table(pd.DataFrame(rows), "Your documents")
        else:
            print("You do not have any files yet.")
        _dashboard()
        choices = {
            "1": "change user preferences",
            "2": "upload a new document",
            "3": "create a new document",
            "4": "delete an existing document",
            "5": "rename an existing document",
            "6": "edit an existing document",
            "7": "check document conflicts",
            "8": "set individual seat prices",
            "9": "set section seat prices",
            "10": "negotiate an individual seat price with the contractor",
            "11": "negotiate a section price with the contractor",
            "12": "negotiate all seat prices by section",
            "13": "negotiate all seat prices by individual seat",
        }
        if user.name.is_admin():
            choices["a"] = "manage users"
        menu_text = "\n".join(f"  {k}  {v}" for k, v in choices.items())
        menu_text += "\n  q  logout"
        choice = helpers.ask_choice(f"Choose:\n{menu_text}\n: ",
                                    list(choices) + ["q"])
        if choice == "q":
            if logout_menu():
                return "logout"
            continue
        directory = Directory(user)
        if choice == "1":
            if preferences_menu(sheet) == "logout":
                return "logout"
        elif choice == "2":
            upload_document_menu(directory)
        elif choice == "3":
            create_document_menu(directory)
        elif choice == "4":
            delete_document_menu(directory)
        elif choice == "5":
            rename_document_menu(directory)
        elif choice == "6":
            document = _pick_document(directory, "edit")
            if document is not None:
                edit_specific_document_menu(directory, document, sheet)
        elif choice == "7":
            check_conflicts_menu(directory)
        elif choice == "8":
            set_seat_price_menu(directory)
        elif choice == "9":
            set_section_price_menu(directory)
        elif choice == "10":
            negotiate_individual_seat_price_menu(directory)
        elif choice == "11":
            negotiate_section_price_menu(directory)
        elif choice == "12":
            negotiate_all_by_section_menu(directory)
        elif choice == "13":
            negotiate_all_by_individual_menu(directory)
        elif choice == "a" and user.name.is_admin():
            manage_users_menu(sheet)

def logout_menu():
    """
    Ask the user to confirm logging out.

    Returns:
        bool: True when they proceed to the Login Menu, False to cancel.
    """
    helpers.banner("Logout Menu")
    if helpers.confirm("Proceed with logging out? (y/n): "):
        session.reset()
        print("Logged out.")
        return True
    print("  Logout cancelled; returning to View Documents.")
    return False

def _pick_document(directory, verb, caller="view"):
    """
    Present the user's documents and return the chosen one.

    Args:
        directory (Directory): The user's directory.
        verb (str): What will be done to the document (for the prompt).
        caller (str): Menu the user came from.

    Returns:
        Document or None: The chosen document, or None to back out.
    """
    if not directory.documents:
        print(f"You have no documents to {verb}.")
        return None
    names = list(directory.documents)
    print("  Documents:")
    for index, name in enumerate(names):
        print(f"    {index + 1}. {name} ({classify(name)})")
    pick = helpers.ask_int(f"Which document do you want to {verb} "
                           f"(1-{len(names)}, q to cancel)? ")
    if pick is None or not 1 <= pick <= len(names):
        return None
    return directory.documents[names[pick - 1]]

def upload_document_menu(directory):
    """
    Copy an external file into the user's directory.

    Args:
        directory (Directory): The user's directory.
    """
    helpers.banner("Upload Document Menu")
    valid = [number for number, _, _ in DOCUMENT_TYPES]
    labels = {number: label for number, label, _ in DOCUMENT_TYPES}
    choice = helpers.ask_choice(
        "What category of document do you want to upload?\n  "
        + "\n  ".join(f"{n}  {labels[n]}" for n in valid)
        + "\n  q  back\n: ", valid)
    if choice == "q":
        return
    for attempt in (1, 2):
        source = helpers.ask("Paste the location of your file: ")
        if source.lower() == "q":
            return
        suffix = Path(source.strip("'\"").replace("\\", "/")).suffix.lower()
        # Take just the extension (".csv"), lowercased, after the same
        # quote/backslash normalization the copy uses — so the gate and
        # the actual copy agree on which file they're talking about.
        if suffix not in READABLE_TYPES:
            # Refuse BEFORE copying: the design doc's file-type promise
            # is .txt/.csv/.tsv/.md/.xlsx; an .exe renamed .txt stops at
            # the door instead of entering the user directory at all.
            print(f"  x Unsupported file type {suffix!r}; the program "
                  f"reads {', '.join(READABLE_TYPES)}.")
            if attempt == 2:
                return  # mirrors the two-try budget for copy failures
            continue    # re-prompt for a better path
        try:
            origin = source.strip("'\"")
            shutil.copy(origin, directory.path / origin.split("/")[-1])
            break
        except (OSError, shutil.Error) as error:
            print(f"  x The upload failed: {error}")
            if attempt == 2:
                print("  x Upload abandoned after two failures.")
                return
            print("  You can try one more time.")
    directory.refresh()
    new_name = origin.split("/")[-1]
    if not _is_appropriate(new_name):
        directory.documents.pop(new_name, None)
        (directory.path / new_name).unlink(missing_ok=True)
        return
    print(f"  Uploaded {new_name} successfully to your user directory.")
    helpers.guest_reminder("uploaded a document")
    if helpers.confirm("Edit the file in the program now? (y/n): "):
        document = make_document(directory.path / new_name, absolute=True)
        edit_specific_document_menu(directory, document, None)

def create_document_menu(directory):
    """
    Create an empty, correctly-headed document.

    Args:
        directory (Directory): The user's directory.
    """
    helpers.banner("Create Document Menu")
    valid = [number for number, _, _ in DOCUMENT_TYPES]
    labels = {number: label for number, label, _ in DOCUMENT_TYPES}
    choice = helpers.ask_choice(
        "Which type of document do you wish to create?\n  "
        + "\n  ".join(f"{n}  {labels[n]}" for n in valid)
        + "\n  q  back to View Documents\n: ", valid)
    if choice == "q":
        return
    cls = dict(zip(valid, (c for _, _, c in DOCUMENT_TYPES)))[choice]
    while True:
        name = helpers.ask("Create a unique name for the document "
                           "(q to cancel): ")
        if name.lower() == "q":
            return
        if not name.lower().endswith(".csv"):
            name += ".csv"
        if not _is_appropriate(name):
            continue
        if directory.has(name):
            print("  x A document with that name already exists in your "
                  "directory; names must be unique.")
            continue
        break
    document = cls(directory.path / name, absolute=True,
                   columns=list(cls.EXPECTED_COLUMNS))
    document.save()
    directory.refresh()
    print(f"  Created empty document {name}.")
    if helpers.confirm("Proceed to edit it now? (y/n): "):
        fresh = make_document(document.path, absolute=True)
        edit_specific_document_menu(directory, fresh, None)

def delete_document_menu(directory, caller_document=None):
    """
    Delete a document after preview and two confirmations.

    Args:
        directory (Directory): The user's directory.
        caller_document (Document, optional): The document the user was
            editing, when arriving from the Edit menu.
    """
    helpers.banner("Delete Document Menu")
    document = _pick_document(directory, "delete")
    if document is None:
        return
    print(f"\n  Preview of {document.name}:")
    helpers.print_table(document.head(15))
    if not helpers.confirm("Are you sure you want to delete this document? "
                           "(y/n): "):
        print("  Deletion cancelled; the document remains.")
        return
    if not helpers.confirm("Please confirm a second time (y/n): "):
        print("  Deletion cancelled; the document remains.")
        return
    try:
        (directory.path / document.name).unlink()
        directory.refresh()
        print(f"  Deleted {document.name}.")
        helpers.guest_reminder("deleted a document")
    except OSError as error:
        print(f"  x Deletion failed: {error}")

def rename_document_menu(directory):
    """
    Rename a document after uniqueness and offensiveness checks.

    Args:
        directory (Directory): The user's directory.
    """
    helpers.banner("Rename Document Menu")
    document = _pick_document(directory, "rename")
    if document is None:
        return
    old_name = document.name
    while True:
        new_name = helpers.ask(f"New name for {old_name} (q to cancel): ")
        if new_name.lower() == "q":
            return
        if not _is_appropriate(new_name):
            continue
        if directory.has(new_name):
            print("  x That name is taken; the new name must be unique in "
                  "your directory.")
            continue
        break
    if not helpers.confirm(f"Rename '{old_name}' to '{new_name}'? (y/n): "):
        print("  Rename cancelled.")
        return
    (directory.path / old_name).rename(directory.path / new_name)
    directory.refresh()
    print(f"  Renamed to {new_name}.")

def edit_specific_document_menu(directory, document, sheet):
    """
    Show a document and edit rows/columns/values in place.

    Args:
        directory (Directory): The user's directory.
        document (Document): The document being edited.
        sheet (CredentialsSheet, optional): Passed through to sibling
            menus (unused directly, kept for menu provenance).
    """
    while True:
        helpers.banner(f"Edit Specific Document Menu — {document.name}")
        helpers.print_table(document)
        choice = helpers.ask_choice(
            "Choose:\n  c  change a value (checked against the data type)\n"
            "  n  add a new row\n  r  remove a row\n  d  delete this "
            "document\n  m  rename this document\n  x  check document "
            "conflicts\n  q  back to View Documents: ",
            ["c", "n", "r", "d", "m", "x", "q"])
        if choice == "q":
            return
        if choice == "c":
            column = helpers.ask(
                f"Column name or number (0-{len(document.columns) - 1}): ") # f-string with set math that 
            row = helpers.ask_int("Row number: ", 0, max(len(document) - 1, 0))
            if row is None:
                continue
            try:
                column_arg = int(column) if column.isdigit() else column
                current = document.get_value(row, column_arg)
            except Exception:
                continue # repeats the question if the suggested change in value is wrong
            value = helpers.ask(f"New value (currently {current!r}, "
                                "q to cancel): ")
            if value.lower() == "q":
                continue
            ok, coerced = document.validate_cell(column_arg, value)
            if not ok:
                continue
            if document.set_value(row, column_arg, coerced):
                if document.save():
                    print("  Value updated and document saved.")
                    helpers.guest_reminder("edited a document")
        elif choice == "n":
            content = {}
            for column in document.columns:
                content[column] = helpers.ask(f"  value for {column}: ")
            index = helpers.ask_int("Insert at row index "
                                    f"(0-{len(document)})? ", 0,
                                    len(document))
            if index is not None and document.new_row(index, content):
                document.save()
                print("  Row added and document saved.")
                helpers.guest_reminder("added a row to a document")
        elif choice == "r":
            index = helpers.ask_int("Remove which row index? ", 0,
                                    max(len(document) - 1, 0))
            if index is not None and document.remove_row(index):
                document.save()
                print("  Row removed and document saved.")
        elif choice == "d":
            delete_document_menu(directory, document)
            return
        elif choice == "m":
            rename_document_menu(directory)
            return
        elif choice == "x":
            check_conflicts_menu(directory)

def check_conflicts_menu(directory):
    """
    Run the four-phase conflict check over the user's directory.

    Args:
        directory (Directory): The user's directory.
    """
    helpers.banner("Check Document Conflict Menu")
    run_all_checks(directory)

# ---------------------------------------------------------------------------
# Pricing menus
# ---------------------------------------------------------------------------

def _pick_event(world, event=None):
    """
    Let the user pick an event unless one was already passed in.

    Args:
        world (dict): Output of :func:`world.build_world`.
        event (Event, optional): Pre-selected event.

    Returns:
        Event or None: The chosen event.
    """
    if event is not None:
        return event
    events = world["events"]
    if not events:
        print("  You need an Event Schedule before setting prices.")
        return None
    for index, candidate in enumerate(events):
        print(f"    {index + 1}. {candidate.name} at {candidate.venue} "
              f"({candidate.category})")
    pick = helpers.ask_int(f"Select the event (1-{len(events)}, q to "
                           "cancel): ", 1, len(events))
    return None if pick is None else events[pick - 1]

def _pick_section(venue, event):
    """
    Let the user pick an available section of a venue.

    Args:
        venue (Venue): Venue whose sections are listed.
        event (Event): Event restricting availability.

    Returns:
        Section or None: The chosen section.
    """
    available = set(event.floor_sections_available)
    sections = [s for s in venue.sections.values() if s.name in available]
    if not sections:
        print("  No sections are available for this event.")
        return None
    for index, section in enumerate(sections):
        print(f"    {index + 1}. {section.name} ({len(section.seats)} seats, "
              f"utility {section.utility}, base price "
              f"${section.base_price:,.2f})")
    pick = helpers.ask_int(f"Choose a section (1-{len(sections)}, q to "
                           "cancel): ", 1, len(sections))
    return None if pick is None else sections[pick - 1]

def _fee_context(world, event):
    """
    Gather contractor fee and average card fees for one event.

    Args:
        world (dict): Output of :func:`world.build_world`.
        event (Event): The event being priced.

    Returns:
        tuple: ``(pc_fee, interchange, assessment, markup)``.
    """
    pc_fee = pricing.contractor_fee(world["fee_table_doc"], event.contractor)
    interchange, assessment, markup = pricing.average_card_fees(
        world["card_fees_doc"])
    return pc_fee, interchange, assessment, markup

def set_seat_price_menu(directory, event=None, venue=None):
    """
    Show the Set Seat Price Menu.

    Args:
        directory (Directory): The user's directory.
        event (Event, optional): Event already chosen upstream.
        venue (Venue, optional): Venue already chosen upstream.
    """
    helpers.banner("Set Seat Price Menu")
    world = build_world(directory)
    event = _pick_event(world, event)
    if event is None:
        return
    venue = venue or event.venue
    if venue is None:
        print("  x That event's venue does not exist.")
        return
    section = _pick_section(venue, event)
    if section is None:
        return
    seats = section.seats
    if not seats:
        print("  This section has no seats in the Seat Sheet.")
        return
    for index, seat in enumerate(seats[:40]):
        print(f"    {index + 1}. {seat.seat_id}")
    pick = helpers.ask_int(f"Choose the seat (1-{min(len(seats), 40)}, q to "
                           "cancel): ", 1, min(len(seats), 40)) # min and max calculated in fstring
    if pick is None:
        return
    seat = seats[pick - 1]
    seat_doc = world["seat_doc"]
    while True:
        current = pricing.stored_seat_price(seat_doc, seat)
        pc_fee, inter, assess, markup = _fee_context(world, event) # assigning multiple variables on the same line as part of a tuple is very space efficient
        recommended = pricing.section_base_price(
            venue, section, event, world["cash_flow_doc"])
        computed = pricing.seat_price(recommended, pc_fee, inter, assess,
                                      markup)
        print(f"\n  Current price for {seat.seat_id}: ${current:,.2f}"
              + ("  (default $999,999.99 — seat is effectively unavailable)"
                 if current == DEFAULT_SEAT_PRICE else ""))
        choice = helpers.ask_choice(
            "Choose:\n  v  view the price formula\n  f  apply a price based "
            "on the formula\n  m  apply a new price with no calculation\n"
            "  q  back\n: ", ["v", "f", "m", "q"])
        if choice == "q":
            return
        if choice == "v":
            print(f"  seat_price = base_price {recommended:.2f} "
                  f"* (1 + contractor_fee {pc_fee}) * (1 + interchange "
                  f"{inter:.4f} + assessment {assess:.4f} + markup "
                  f"{markup:.4f}) * (1 - discount)")
            print(f"             = ${computed:,.2f} at discount 0")
        elif choice == "f":
            discount = helpers.ask_float(
                "Discount rate (0 to 1, q to cancel): ",
                minimum=0.0, maximum=1.0)
            if discount is None:
                return
            price = pricing.seat_price(recommended, pc_fee, inter, assess,
                                       markup, discount)
            if pricing.assign_seat_price(seat_doc, seat, price):
                print(f"  {seat.seat_id} priced at ${price:,.2f} and saved.")
                helpers.guest_reminder("set a seat price")
            return
        elif choice == "m":
            price = helpers.ask_float("New price in USD: ", minimum=0)
            if price is not None and pricing.assign_seat_price(seat_doc, seat,
                                                               price):
                print(f"  {seat.seat_id} priced at ${price:,.2f} and saved.")
            return

def set_section_price_menu(directory, event=None, venue=None):
    """
    Show the Set Section Price Menu.

    Args:
        directory (Directory): The user's directory.
        event (Event, optional): Event already chosen upstream.
        venue (Venue, optional): Venue already chosen upstream.
    """
    helpers.banner("Set Section Price Menu")
    world = build_world(directory)
    event = _pick_event(world, event)
    if event is None:
        return
    venue = venue or event.venue
    section = _pick_section(venue, event)
    if section is None:
        return
    seat_doc = world["seat_doc"]
    print(f"\n  Prices in section {section.name}:")
    for seat in section.seats:
        print(f"    {seat.seat_id}: "
              f"${pricing.stored_seat_price(seat_doc, seat):,.2f}")
    choice = helpers.ask_choice(
        "Choose:\n  f  apply the calculated formula price to the whole "
        "section\n  m  apply one new price with no calculation\n"
        "  q  back\n: ", ["f", "m", "q"])
    if choice == "q":
        return
    if choice == "f":
        recommended = pricing.section_base_price(
            venue, section, event, world["cash_flow_doc"])
        pc_fee, inter, assess, markup = _fee_context(world, event)
        discount = helpers.ask_float(
            "Discount rate (0 to 1, q to cancel): ",
            minimum=0.0, maximum=1.0)
        if discount is None:
            return
        price = pricing.seat_price(recommended, pc_fee, inter, assess,
                                   markup, discount)
        if pricing.assign_section_price(seat_doc, venue, section.name, price):
            print(f"  Section {section.name} priced at ${price:,.2f} per "
                  "seat (saved).")
            helpers.guest_reminder("set a section price")
    elif choice == "m":
        price = helpers.ask_float("New price per seat in USD: ", minimum=0)
        if price is not None:
            pricing.assign_section_price(seat_doc, venue, section.name, price)

def _negotiate_fee(world, event, starting_fee):
    """
    Run the contractor negotiation loop for one fee.

    Args:
        world (dict): Output of :func:`world.build_world`.
        event (Event): Event whose contractor is negotiating.
        starting_fee (float): The contractor's opening fee.

    Returns:
        float: The agreed fee (starting_fee if the user walks away).
    """
    fee = starting_fee
    print(f"  Contractor '{event.contractor}' opens at a fee of {fee:.3%}. "
          "Offer lower fees until you reach a deal (q to accept their "
          "current fee).")
    for _ in range(5):
        offer = helpers.ask_float("Your offer (proportion, e.g. 0.04): ")
        if offer is None:
            return fee
        accepted, counter = pricing.contractor_counter(fee, offer)
        if accepted:
            print(f"  Deal! The contractor accepts {offer:.3%}.")
            return offer
        fee = counter
        print(f"  The contractor counters at {fee:.3%}.")
    print(f"  The contractor stops negotiating; final fee {fee:.3%}.")
    return fee

def negotiate_individual_seat_price_menu(directory, event=None):
    """
    Negotiate the contractor fee for one seat, then price it.

    Args:
        directory (Directory): The user's directory.
        event (Event, optional): Pre-selected event.
    """
    helpers.banner("Negotiate Individual Seat Price Menu")
    world = build_world(directory)
    event = _pick_event(world, event)
    if event is None:
        return
    venue = event.venue
    section = _pick_section(venue, event)
    if section is None or not section.seats:
        return
    seat = section.seats[0]
    if len(section.seats) > 1:
        pick = helpers.ask_int(f"Which seat 1-{len(section.seats)} "
                               f"of {section.name}? ", 1, len(section.seats))
        if pick is None:
            return
        seat = section.seats[pick - 1]
    pc_fee = _negotiate_fee(world, event, pricing.contractor_fee(
        world["fee_table_doc"], event.contractor))
    inter, assess, markup = pricing.average_card_fees(world["card_fees_doc"])
    base = pricing.section_base_price(venue, section, event,
                                      world["cash_flow_doc"])
    price = pricing.seat_price(base, pc_fee, inter, assess, markup)
    if pricing.assign_seat_price(world["seat_doc"], seat, price):
        print(f"  {seat.seat_id} priced at ${price:,.2f} with the negotiated "
              "fee (saved).")
        helpers.guest_reminder("negotiated a seat price")

def negotiate_section_price_menu(directory, event=None):
    """
    Negotiate the contractor fee for one section, then price it.

    Args:
        directory (Directory): The user's directory.
        event (Event, optional): Pre-selected event.
    """
    helpers.banner("Negotiate Section Price Menu")
    world = build_world(directory)
    event = _pick_event(world, event)
    if event is None:
        return
    section = _pick_section(event.venue, event)
    if section is None:
        return
    pc_fee = _negotiate_fee(world, event, pricing.contractor_fee(
        world["fee_table_doc"], event.contractor))
    inter, assess, markup = pricing.average_card_fees(world["card_fees_doc"])
    base = pricing.section_base_price(event.venue, section, event,
                                      world["cash_flow_doc"])
    price = pricing.seat_price(base, pc_fee, inter, assess, markup)
    if pricing.assign_section_price(world["seat_doc"], event.venue,
                                    section.name, price):
        print(f"  Section {section.name} priced at ${price:,.2f} per seat "
              "(saved).")

def _negotiate_all_menu(directory, by_section, event=None):
    """
    Negotiate every section's (or seat's) price for one event.

    Args:
        directory (Directory): The user's directory.
        by_section (bool): True for per-section negotiation, False for
            per-individual-seat negotiation.
        event (Event, optional): Pre-selected event.
    """
    title = ("Negotiate All Seat Prices by Section" if by_section
             else "Negotiate All Seat Prices by Individual Seat")
    helpers.banner(title + " Menu")
    world = build_world(directory)
    event = _pick_event(world, event)
    if event is None:
        return
    venue = event.venue
    available = set(event.floor_sections_available)
    sections = [s for s in venue.sections.values() if s.name in available]
    for section in sections:
        if not by_section and section.seats:
            for seat in section.seats[:5]:
                pc_fee = _negotiate_fee(world, event,
                                        pricing.contractor_fee(
                                            world["fee_table_doc"],
                                            event.contractor))
                inter, assess, markup = pricing.average_card_fees(
                    world["card_fees_doc"])
                base = pricing.section_base_price(venue, section, event,
                                                  world["cash_flow_doc"])
                price = pricing.seat_price(base, pc_fee, inter, assess,
                                           markup)
                pricing.assign_seat_price(world["seat_doc"], seat, price)
                print(f"  {seat.seat_id} priced at ${price:,.2f}.")
            continue
        pc_fee = _negotiate_fee(world, event, pricing.contractor_fee(
            world["fee_table_doc"], event.contractor))
        inter, assess, markup = pricing.average_card_fees(
            world["card_fees_doc"])
        base = pricing.section_base_price(venue, section, event,
                                          world["cash_flow_doc"])
        price = pricing.seat_price(base, pc_fee, inter, assess, markup)
        pricing.assign_section_price(world["seat_doc"], venue, section.name,
                                     price)
        print(f"  Section {section.name} priced at ${price:,.2f} per seat.")
    print("  All prices saved.")

def negotiate_all_by_section_menu(directory, event=None):
    """
    Negotiate every section price simultaneously.

    Args:
        directory (Directory): The user's directory.
        event (Event, optional): Pre-selected event.
    """
    _negotiate_all_menu(directory, True, event)

def negotiate_all_by_individual_menu(directory, event=None):
    """
    Negotiate every individual seat price simultaneously.

    Args:
        directory (Directory): The user's directory.
        event (Event, optional): Pre-selected event.
    """
    _negotiate_all_menu(directory, False, event)
