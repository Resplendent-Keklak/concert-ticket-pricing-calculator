"""
Document classes: a pandas ``DataFrame`` wrapper with file persistence.

A :class:`Document` is a :class:`pandas.DataFrame` that knows where it
came from (:attr:`Document.path`), what kind of file it is
(:attr:`Document.file_type`), and how to save itself, gain rows, lose
rows, read values, write values, and check itself for internal errors.
Subclasses pin down the expected columns for each spreadsheet the program
understands (credentials sheet, seat sheet, event schedule, ...).
"""
import os
from pathlib import Path

import pandas as pd

from policies import (
    EVENT_TYPES,
    STANDING_ROOM_VALUES,
)
from session import PROGRAM_DOCS_DIR

#: Extensions :class:`Document` can read and write.
READABLE_TYPES = (".txt", ".csv", ".tsv", ".md", ".xlsx")

def markdown_table(df):
    """
    Render a DataFrame as a GitHub-flavoured markdown table.

    Args:
        df (pandas.DataFrame): Table to render.

    Returns:
        str: The markdown source of the table.
    """
    if df is None or len(df) == 0:
        return "(empty table)"
    columns = [str(c) for c in df.columns]
    lines = ["| " + " | ".join(columns) + " |", # Print the header fancily!
             "| " + " | ".join(["---"] * len(columns)) + " |"]
    for _, row in df.iterrows():
        cells = [("" if pd.isna(v) else str(v)) for v in row.tolist()]
        # Prepare the cells to be printable
        lines.append("| " + " | ".join(cells) + " |") # Prints each cell in the table
    return "\n".join(lines)

class Document(pd.DataFrame):
    """
    A readable, savable spreadsheet-like document.

    Attributes:
        path (str): Path to the source file; absolute, or relative to the
            ``Program Docs`` folder unless ``absolute`` was True.
        file_type (str): One of ``".txt"``, ``".csv"``, ``".tsv"``,
            ``".md"``, or ``".xlsx"``.
        readable (bool): True when the file type is supported.
        empty (bool): True when the source held no data rows.
        contents (pandas.DataFrame): The rows themselves; since
            :class:`Document` subclasses ``DataFrame``, this is ``self``.
    """
    _metadata = ["path", "file_type", "readable", "_is_empty"]

    #: Ordered mapping of column name -> dtype name; subclasses override.
    EXPECTED_COLUMNS = {} # empty set because by default no columns should be expected

    #: True when the document type legitimately carries extra columns
    #: beyond EXPECTED_COLUMNS (e.g. Venue Description's section columns).
    ALLOWS_EXTRA_COLUMNS = False

    def __init__(self, path, absolute=False, *args, **kwargs):
        """
        Initialize the document by loading its source file.

        Args:
            path (str): Path to the source file; either absolute or
                relative to the ``Program Docs`` directory depending on
                ``absolute``.
            absolute (bool): When False (default), ``path`` is treated as
                relative to ``Program Docs``.
            *args: Passed through to ``pandas.DataFrame.__init__``.
            **kwargs: Passed through to ``pandas.DataFrame.__init__``.
        """
        resolved = Path(path) if absolute else (PROGRAM_DOCS_DIR / str(path)) # assigns the absolute path
        data = pd.DataFrame()
        file_type = resolved.suffix.lower() or ".csv" # default type is CSV
        if resolved.exists() and file_type in READABLE_TYPES:
            data = self._read_file(resolved, file_type) # only read the file if its absolute path exists
        pd.DataFrame.__init__(self, data, *args, **kwargs)
        self.path = str(resolved)
        self.file_type = file_type
        self.readable = file_type in READABLE_TYPES
        self._is_empty = len(data) == 0

    @property # this decorator makes name a property rather than anything else
    def name(self):
        """str: The document's file name (basename of its path)."""
        return Path(self.path).name

    # -- loading / saving ---------------------------------------------------

    @staticmethod # this decorator makes this method static
    def _read_file(resolved, file_type):
        """
        Read a file into a plain DataFrame.

        Args:
            resolved (pathlib.Path): Existing file to read.
            file_type (str): Extension determining the reader.

        Returns:
            pandas.DataFrame: The loaded data (empty on failure/no rows).
        """
        try:
            if file_type == ".csv":
                return pd.read_csv(resolved, keep_default_na=False)
            if file_type == ".tsv":
                return pd.read_csv(resolved, sep="\t", keep_default_na=False)
            if file_type == ".xlsx":
                return pd.read_excel(resolved)
            if file_type == ".md":
                rows = [line.strip().strip("|").split("|")
                        for line in Path(resolved).read_text().splitlines()
                        if line.strip().startswith("|")]
                rows = [r for r in rows
                        if not all(set(c) <= set("-: ") for c in r)]
                if not rows:
                    return pd.DataFrame()
                header, *body = [[c.strip() for c in r] for r in rows]
                return pd.DataFrame(body, columns=header)
            if file_type == ".txt":
                text = Path(resolved).read_text().splitlines()
                return pd.DataFrame({"line": text}) if text \
                    else pd.DataFrame()
        except pd.errors.EmptyDataError:
            return pd.DataFrame()
        except (UnicodeDecodeError, OSError, ValueError,
                zipfile.BadZipFile) as error:
            # The four real-world ways a misnamed/binary file explodes
            # during load: UnicodeDecodeError (binary named .csv/.txt),
            # OSError (permissions vanished mid-read), ValueError and
            # BadZipFile (openpyxl on a fake .xlsx). Catching them here
            # turns a fatal traceback into a warned-but-empty document;
            # main's loop keeps running and the user can delete the file.
            print(f"  x Could not read {resolved} as {file_type}: {error} "
                  "— loaded it as empty. Check the file's real format.")
            return pd.DataFrame()
        return pd.DataFrame()

    def save(self, path=None):
        """
        Save the document to its original file (or a new path).

        Args:
            path (str, optional): Destination; defaults to
                :attr:`Document.path`.

        Returns:
            bool: True when the save succeeded.
        """
        target = Path(path) if path is not None else Path(self.path)
        target.parent.mkdir(parents=True, exist_ok=True)
        file_type = target.suffix.lower()
        try:
            if file_type == ".csv":
                self.to_csv(target, index=False)
            elif file_type == ".tsv":
                self.to_csv(target, sep="\t", index=False)
            elif file_type == ".xlsx":
                self.to_excel(target, index=False)
            elif file_type == ".md":
                target.write_text(markdown_table(self) + "\n")
            else:
                target.write_text(self.to_string(index=False) + "\n")
            self._is_empty = len(self) == 0
            return True
        except OSError as error:
            print(f"  x Saving failed: {error}")
            return False

    # -- row / cell editing ---------------------------------------------------

    def new_row(self, index, content):
        """
        Insert a row at a given index with specified content.

        Args:
            index (int): Where to insert (``len(self)`` appends).
            content (dict or list): Column -> value mapping, or values in
                column order.

        Returns:
            bool: True when the row was inserted.
        """
        if isinstance(content, dict):
            row = pd.DataFrame([content], columns=self.columns.tolist())
        else:
            if len(content) != len(self.columns):
                print("  x The new row must have exactly "
                      f"{len(self.columns)} values.")
                return False
            row = pd.DataFrame([content], columns=self.columns.tolist())
        index = max(0, min(int(index), len(self)))
        merged = pd.concat([self.iloc[:index], row, self.iloc[index:]])
        merged = merged.reset_index(drop=True)
        self._update_from(merged)
        return True

    def remove_row(self, index):
        """
        Remove the row at a specified index.

        Args:
            index (int): Position of the row to delete.

        Returns:
            bool: True when a row was removed.
        """
        if not 0 <= index < len(self):
            print(f"  x Row {index} does not exist (0-{len(self) - 1}).")
            return False
        merged = self.drop(self.index[index]).reset_index(drop=True)
        self._update_from(merged)
        return True

    def get_value(self, row, column):
        """
        Retrieve the value at a given row and column.

        Args:
            row (int): Row position.
            column (int or str): Column position or header name.

        Returns:
            object: The value, or None when out of range.
        """
        try:
            if isinstance(column, int):
                return self.iat[row, column]
            return self.loc[self.index[row], column]
        except (IndexError, KeyError):
            print(f"  x No value at row {row}, column {column}.")
            return None

    def set_value(self, row, column, value):
        """
        Alter a specific value given row, column, and replacement.

        Args:
            row (int): Row position.
            column (int or str): Column position or header name.
            value (object): Replacement value.

        Returns:
            bool: True when the value was written.
        """
        try:
            if isinstance(column, int):
                self.iat[row, column] = value
            else:
                self.loc[self.index[row], column] = value
            return True
        except (IndexError, KeyError):
            print(f"  x Cannot write row {row}, column {column}.")
            return False

    def _update_from(self, merged):
        """
        Copy rows/columns of ``merged`` into this DataFrame in place.

        Args:
            merged (pandas.DataFrame): Replacement content.
        """
        self._update_inplace(merged)

    # -- self-check -----------------------------------------------------

    def check(self, verbose=True):
        """
        Check the document internally for any inconsistencies.

        Goes in order of typical errors when checking a document for
        accuracy.  Not to be confused with the functions that check
        document-to-document consistency (see :mod:`checks`).

        Args:
            verbose (bool): A boolean that adds print statements to help
                with debugging.

        Returns:
            bool: True if the document passes the check or False if the
            document fails.
        """
        if len(self) == 0:
            if verbose:
                print(f"The {self.__class__.__name__} document is empty.")
            return False
        if not self.readable:
            if verbose:
                print(f"The {self.__class__.__name__} document has an "
                      f"unreadable file type: {self.file_type}")
            return False
        dupes = sorted({c for c in self.columns if list(self.columns).count(c) > 1})
        # Set comprehension collects each header appearing more than once;
        # sorted() only for stable message order. Duplicate columns poison
        # everything downstream — self.loc[idx, "fame"] with two "fame"
        # columns returns a DataFrame instead of a scalar, so set_value and
        # check would crash or check the wrong column. Failing the document
        # here surfaces the problem as data rather than as a traceback later.
        if dupes:
            if verbose:
                print(f"The {self.__class__.__name__} document has "
                      f"duplicate columns: {', '.join(dupes)}")
    return False
        missing = [c for c in self.EXPECTED_COLUMNS if c not in self.columns] # list comprehension because it is easier to do it than not do it in this case
        if missing:
            if verbose:
                print(f"The {self.__class__.__name__} document is missing "
                      f"columns: {', '.join(missing)}")
            return False
        unexpected = [
            c for c in self.columns
            if c not in self.EXPECTED_COLUMNS and self.EXPECTED_COLUMNS
            and not self.ALLOWS_EXTRA_COLUMNS]
        if unexpected and verbose:
            print(f"  note: unexpected columns in "
                  f"{self.__class__.__name__}: {', '.join(unexpected)}")
        for column, dtype in self.EXPECTED_COLUMNS.items():
            if not self._column_fits_dtype(column, dtype, verbose):
                return False
        return self._extra_checks(verbose)

    def _extra_checks(self, verbose):
        """
        Hook for subclass-specific consistency rules.

        Args:
            verbose (bool): Print explanations when True.

        Returns:
            bool: Always True in the base class.
        """
        return True

    def _column_fits_dtype(self, column, dtype, verbose):
        """
        Check that every value in a column parses as its dtype.

        Args:
            column (str): Column name.
            dtype (str): One of ``str``, ``int``, ``float``, ``bool``, or
                ``datetime``.
            verbose (bool): Print failures when True.

        Returns:
            bool: True when all non-null values fit the dtype.
        """
        series = self[column]
        for position, value in enumerate(series.tolist()):
            if pd.isna(value) or value == "":
                continue
            try:
                if dtype == "int":
                    if float(value) != int(value):
                        raise ValueError # the type should not be an integer
                    int(value)
                elif dtype == "float":
                    float(value) # anything can be cast to float lol
                elif dtype == "bool":
                    if str(value).strip().lower() not in ("true", "false"):
                        raise ValueError # the type should be a boolean
                elif dtype == "datetime":
                    pd.to_datetime(str(value), format="%Y-%m-%d %H:%M") # we prefer this style over all others because ISO 8601 is the goat
            except (ValueError, TypeError): # if either of these errors are raised
                if verbose:
                    print(f"The {self.__class__.__name__} document has a "
                          f"type error: row {position} of column '{column}' "
                          f"holds {value!r}, which is not a valid {dtype}.")
                return False
        return True

    def validate_cell(self, column, value):
        """Check a proposed cell value against the column's expected dtype.
    
        Args:
            column (int or str): Column position or name.
            value (str): Proposed raw value.
    
        Returns:
            tuple: ``(ok, coerced)`` — on failure ok is False and coerced is
            None; columns without a declared dtype accept anything.
        """
        if isinstance(column, int):
            column = self.columns[column]
        dtype = type(self).EXPECTED_COLUMNS.get(column)
        if dtype is None or value == "":
            return True, value
        try:
            if dtype == "int":
                if float(value) != int(value):
                    raise ValueError
                return True, int(value)
            if dtype == "float":
                number = float(value)
                if not math.isfinite(number):
                    raise ValueError
                return True, number
            if dtype == "bool":
                text = value.strip().lower()
                if text not in ("true", "false"):
                    raise ValueError
                return True, text == "true"
            if dtype == "datetime":
                pd.to_datetime(value, format="%Y-%m-%d %H:%M")
                return True, value
        except (ValueError, TypeError):
            print(f"  x {value!r} is not a valid {dtype} for column "
                  f"'{column}'; try again.")
            return False, None
        return True, value

class CredentialsSheet(Document):
    """The program-wide sheet of every registered account."""
    EXPECTED_COLUMNS = {
        "username": "str",
        "email_address": "str",
        "password": "str",
        "treat_as_guest": "bool",
        "creation_date": "datetime",
        "last_login_date": "datetime",
        "locked_out_date": "datetime",
        "why_locked_out": "str",
    }
    LOCK_REASONS = ("", "too many attempts", "account deletion")

    def _extra_checks(self, verbose):
        """
        Validate usernames, emails, passwords, and lock reasons.

        Args:
            verbose (bool): Print explanations when True.

        Returns:
            bool: True when every row is internally consistent.
        """
        from credentials import Credential # we're doing this in here because it's better than importing it at the top where it isn't really needed
        ok = True
        seen = set()
        for position, row in self.iterrows():
            username = str(row["username"])
            email = str(row["email_address"])
            password = str(row["password"])
            reason = str(row["why_locked_out"])
            if username in seen:
                if verbose:
                    print(f"The CredentialsSheet document has duplicate "
                          f"username '{username}' at row {position}.")
                ok = False
            seen.add(username)
            if not Credential.looks_like_username(username, verbose=False):
                if verbose:
                    print(f"The CredentialsSheet document has an invalid "
                          f"username '{username}' at row {position}.")
                ok = False
            if email and not Credential.looks_like_email(email,
                                                         verbose=False):
                if verbose:
                    print(f"The CredentialsSheet document has an invalid "
                          f"email '{email}' at row {position}.")
                ok = False
            if not Credential.looks_like_password(password, verbose=False):
                if verbose:
                    print(f"The CredentialsSheet document has an invalid "
                          f"password for '{username}' at row {position}.")
                ok = False
            if reason not in self.LOCK_REASONS:
                if verbose:
                    print(f"The CredentialsSheet document has an unknown "
                          f"lock reason '{reason}' at row {position}.")
                ok = False
        return ok

    # -- queries ---------------------------------------------------------

    def row_for(self, username=None, email=None):
        """
        Return the row (as a dict) matching a username or email.

        Args:
            username (str, optional): Exact username to find.
            email (str, optional): Exact email address to find.

        Returns:
            dict or None: The matching row, or None when absent.
        """
        for _, row in self.iterrows():
            if username is not None and str(row["username"]) == username:
                return row.to_dict()
            if (email is not None and str(row.get("email_address", "") or "")
                    == email):
                return row.to_dict()
        return None

    def position_for(self, username=None, email=None):
        """
        Return the row position matching a username or email.

        Args:
            username (str, optional): Exact username to find.
            email (str, optional): Exact email address to find.

        Returns:
            int or None: Position index, or None when absent.
        """
        for position, (_, row) in enumerate(self.iterrows()):
            if username is not None and str(row["username"]) == username:
                return position
            if (email is not None and str(row.get("email_address", "") or "") == email):
                return position
        return None

    def username_taken(self, username, exclude=None):
        """
        Report whether some row already uses this username.

        Args:
            username (str): Candidate username.
            exclude (str, optional): Username to ignore (the caller's own).

        Returns:
            bool: True when another row owns the username.
        """
        if exclude is not None and username == exclude:
            return False
        return self.position_for(username=username) is not None

    def email_taken(self, email, exclude=None):
        """
        Report whether another user already uses this email address.

        Args:
            email (str): Candidate email address.
            exclude (str, optional): Username whose row to ignore.

        Returns:
            bool: True when another row owns the email address.
        """
        position = self.position_for(email=email)
        if position is None:
            return False
        owner = str(self.get_value(position, "username"))
        return exclude is None or owner != exclude

    # -- mutations (each auto-saves) ----------------------------------------

    def add_user(self, username, password, email="", treat_as_guest=False):
        """
        Append a brand-new account row and save the sheet.

        Args:
            username (str): New username.
            password (str): New password.
            email (str, optional): Optional email address.
            treat_as_guest (bool): Remind the user to save often.

        Returns:
            bool: True when the row was added and saved.
        """
        now = pd.Timestamp.now().strftime("%Y-%m-%d %H:%M")
        ok = self.new_row(len(self), {
            "username": username,
            "email_address": email,
            "password": password,
            "treat_as_guest": treat_as_guest,
            "creation_date": now,
            "last_login_date": now,
            "locked_out_date": "",
            "why_locked_out": "",
        })
        return ok and self.save()

    def touch_login(self, username):
        """
        Stamp the last_login_date column and save.

        Args:
            username (str): Who just logged in.
        """
        position = self.position_for(username=username)
        if position is not None:
            self.set_value(position, "last_login_date",
                           pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"))
            self.save()

    def set_password(self, username, password):
        """
        Replace a user's password and save.

        Args:
            username (str): Target account.
            password (str): New password.

        Returns:
            bool: True when updated and saved.
        """
        position = self.position_for(username=username)
        if position is None:
            return False
        ok = self.set_value(position, "password", password)
        return ok and self.save()

    def set_email(self, username, email):
        """
        Replace a user's email address and save.

        Args:
            username (str): Target account.
            email (str): New email address (may be empty).

        Returns:
            bool: True when updated and saved.
        """
        position = self.position_for(username=username)
        if position is None:
            return False
        ok = self.set_value(position, "email_address", email)
        return ok and self.save()

    def set_treat_as_guest(self, username, value):
        """
        Toggle the save-reminders flag and save.

        Args:
            username (str): Target account.
            value (bool): New value for ``treat_as_guest``.

        Returns:
            bool: True when updated and saved.
        """
        position = self.position_for(username=username)
        if position is None:
            return False
        ok = self.set_value(position, "treat_as_guest", value)
        return ok and self.save()

    def lock_user(self, username, reason="too many attempts"):
        """
        Lock an account out and save.

        Args:
            username (str): Account to lock.
            reason (str): ``"too many attempts"`` or
                ``"account deletion"``.

        Returns:
            bool: True when locked and saved.
        """
        position = self.position_for(username=username)
        if position is None:
            return False
        self.set_value(position, "locked_out_date",
                       pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"))
        ok = self.set_value(position, "why_locked_out", reason)
        return ok and self.save()

    def unlock_user(self, username):
        """
        Clear an account's lockout fields and save.

        Args:
            username (str): Account to unlock.

        Returns:
            bool: True when unlocked and saved.
        """
        position = self.position_for(username=username)
        if position is None:
            return False
        self.set_value(position, "locked_out_date", "")
        ok = self.set_value(position, "why_locked_out", "")
        return ok and self.save()

    def delete_user(self, username):
        """
        Remove a user's row entirely and save.

        Args:
            username (str): Account to delete.

        Returns:
            bool: True when removed and saved.
        """
        position = self.position_for(username=username)
        if position is None:
            return False
        ok = self.remove_row(position)
        return ok and self.save()


class VenueDescription(Document):
    """Venue names, supported events, and per-section seat data."""
    EXPECTED_COLUMNS = {
        "venue_name": "str",
        "event_support": "str",
        "total_seats": "int",
    }
    ALLOWS_EXTRA_COLUMNS = True

    def _extra_checks(self, verbose):
        """
        Verify that total_seats equals the sum of the *_seats columns.

        Args:
            verbose (bool): Print explanations when True.

        Returns:
            bool: True when every row's totals add up.
        """
        ok = True
        seat_columns = [c for c in self.columns if c.endswith("_seats")
                        and c != "total_seats"]
        for position, row in self.iterrows():
            parts = sum(int(row[c]) for c in seat_columns
                        if str(row[c]).strip() not in ("", "nan"))
            if int(row["total_seats"]) != parts:
                if verbose:
                    print(f"The VenueDescription document has an arithmetic "
                          f"error: venue '{row['venue_name']}' claims "
                          f"{row['total_seats']} total seats but the section "
                          f"columns add to {parts}.")
                ok = False
        return ok

class SeatSheet(Document):
    """Individual seats with section, row, column, and aisle access."""
    EXPECTED_COLUMNS = {
        "seat_id": "str",
        "venue": "str",
        "section": "str",
        "standing_room": "str",
        "row": "str",
        "column": "str",
        "aisle_access": "bool",
    }
    def _extra_checks(self, verbose):
        """
        Verify standing-room values and seat-id naming policy.

        Args:
            verbose (bool): Print explanations when True.

        Returns:
            bool: True when every seat id matches its attributes.
        """
        ok = True
        for position, row in self.iterrows():
            if str(row["standing_room"]) not in STANDING_ROOM_VALUES:
                if verbose:
                    print(f"The SeatSheet document has an unknown "
                          f"standing_room '{row['standing_room']}' at row "
                          f"{position}.")
                ok = False
            expected = build_seat_id(row["section"], row["row"], row["column"],
                                     row["aisle_access"])
            if str(row["seat_id"]) != expected:
                if verbose:
                    print(f"The SeatSheet document has a bad seat_id "
                          f"'{row['seat_id']}' at row {position}; expected "
                          f"'{expected}'.")
                ok = False
        return ok

class EventSchedule(Document):
    """Upcoming events: venue, category, performers, contractor, times."""
    EXPECTED_COLUMNS = {
        "event_name": "str",
        "venue": "str",
        "event_type": "str",
        "floor_sections_available": "str",
        "performer_1": "str",
        "performer_2": "str",
        "contractor": "str",
        "event_start": "datetime",
        "event_end": "datetime",
    }
    def _extra_checks(self, verbose):
        """
        Verify each event_type is one of the allowed categories.

        Args:
            verbose (bool): Print explanations when True.

        Returns:
            bool: True when every category is known.
        """
        ok = True
        for position, row in self.iterrows():
            if str(row["event_type"]) not in EVENT_TYPES:
                if verbose:
                    print(f"The EventSchedule document has an unknown "
                          f"category '{row['event_type']}' at row {position}.")
                ok = False
        return ok

class PerformerDatabase(Document):
    """Performers, the acts they can do, fame multipliers, home venues."""
    EXPECTED_COLUMNS = {
        "performer": "str",
        "performances": "str",
        "league": "str",
        "fame": "float",
        "home_venue": "str",
    }
    def _extra_checks(self, verbose):
        """
        Verify fame multipliers are at least 1 when present.

        Args:
            verbose (bool): Print explanations when True.

        Returns:
            bool: True when every fame value is valid.
        """
        ok = True
        for position, row in self.iterrows():
            fame = row.get("fame")
            if str(fame).strip() != "" and not pd.isna(fame):
                if float(fame) < 1:
                    if verbose:
                        print(f"The PerformerDatabase document has fame "
                              f"{fame} (< 1) for '{row['performer']}' at row "
                              f"{position}.")
                    ok = False
        return ok

class EventCashFlow(Document):
    """
    Real or expected cash flows for one event."""
    EXPECTED_COLUMNS = {
        "cash_flow_reason": "str",
        "unit_amount": "float",
        "expense": "bool",
        "units_transferred": "float",
        "cash_flow_type": "str",
    }

class PricingContractorFeeTable(Document):
    """Decimal markups pricing contractors apply."""
    EXPECTED_COLUMNS = {
        "contractor": "str",
        "fee": "float",
    }
    def _extra_checks(self, verbose):
        """
        Verify fees lie between 0 and 1.

        Args:
            verbose (bool): Print explanations when True.

        Returns:
            bool: True when every fee is a valid proportion.
        """
        ok = True
        for _, row in self.iterrows():
            if not 0 <= float(row["fee"]) <= 1:
                if verbose:
                    print(f"The PricingContractorFeeTable document has a fee "
                          f"of {row['fee']} for contractor "
                          f"'{row['contractor']}', which is not a proportion "
                          f"between 0 and 1.")
                ok = False
        return ok

class AcceptedCreditCardFeesSheet(Document):
    """Processing fees of payment methods venues accept."""
    EXPECTED_COLUMNS = {
        "method": "str",
        "interchange_fee": "float",
        "assessment_fee": "float",
        "processor_markup": "float",
    }

def build_seat_id(section, row, column, aisle_access):
    """
    Assemble the seat-name-policy identifier for one seat.

    Args:
        section (str): Section code, e.g. ``"FN"``.
        row (str): Row letters, e.g. ``"A"``.
        column (str): Column digits, e.g. ``"10"``.
        aisle_access (bool): Whether the seat touches an aisle.

    Returns:
        str: Seat id such as ``"FN-A10A"``.
    """
    suffix = "A" if str(aisle_access).strip().lower() in ("true", "1") else ""
    return f"{section}-{row}{column}{suffix}"

#: Subclass chosen when a file's name matches one of these keys.
_DOCUMENT_BY_KEYWORD = [
    (("credential",), CredentialsSheet),
    (("venue",), VenueDescription),
    (("seat",), SeatSheet),
    (("schedule", "event_"), EventSchedule),
    (("performer",), PerformerDatabase),
    (("cash",), EventCashFlow),
    (("contractor", "fee"), PricingContractorFeeTable),
    (("credit", "card"), AcceptedCreditCardFeesSheet),
]

def classify(name):
    """
    Guess a document type name from a filename.

    Args:
        name (str): File name to classify.

    Returns:
        str: Human category such as ``"Seat Sheet"`` or ``"Other"``.
    """
    lowered = name.lower()
    labels = {
        CredentialsSheet: "Credentials Sheet",
        VenueDescription: "Venue Description",
        SeatSheet: "Seat Sheet",
        EventSchedule: "Event Schedule",
        PerformerDatabase: "Performer Database",
        EventCashFlow: "Event Cash Flow",
        PricingContractorFeeTable: "Pricing Contractor Fee Table",
        AcceptedCreditCardFeesSheet: "Accepted Credit Card Fees Sheet",
    }
    for keywords, cls in _DOCUMENT_BY_KEYWORD:
        if all(k in lowered for k in keywords):
            return labels[cls]
    return "Other"

def make_document(path, absolute=True):
    """
    Build the right Document subclass for a file.

    Args:
        path (str): Path to the document.
        absolute (bool): Whether ``path`` is already absolute.

    Returns:
        Document: A :class:`Document` (or subclass) instance.
    """
    name = os.path.basename(str(path)).lower()
    for keywords, cls in _DOCUMENT_BY_KEYWORD:
        if all(k in name for k in keywords):
            return cls(path, absolute=absolute)
    return Document(path, absolute=absolute)
