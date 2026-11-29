"""
Document-to-document conflict checking.

A document conflict is a mismatch in the expected versus actual contents
of the documents — a total that does not add up, a name spelled
differently across files, or a row/column missing.  The checker walks
every document in a user's directory and cross-references it against the
others in the order required by the Check Document Conflicts menu:

1. Unexpected row or column for the type of document.
2. Lack of information found easily in another document.
3. Arithmetic error within a document.
4. Arithmetic error between documents.
"""

from documents import classify
from seating import section_code
from world import _as_float, _clean, _column_tier

def check_unexpected_columns(directory):
    """
    Report columns that a document type should (not) have.

    Args:
        directory (Directory): The user's document directory.

    Returns:
        list: Human-readable problem strings.
    """
    problems = []
    for name, doc in directory.documents.items():
        expected = set(doc.EXPECTED_COLUMNS)
        if not expected:
            continue
        actual = set(doc.columns)
        missing = expected - actual - {"price"} # I learned how to use set literals and sets because they seem appropriate for this specific use case
        extra = set() if doc.ALLOWS_EXTRA_COLUMNS else (
            actual - expected - {"price"}) # empty set or missing set
        if missing: # if the missing set is not empty, i.e. if there are missing columns
            problems.append(f"{name}: unexpected rows/columns — missing "
                            f"{', '.join(sorted(missing))} for a "
                            f"{classify(name)}")
        if extra: # if there are extra colums that shouldn't be there
            problems.append(f"{name}: unexpected rows/columns — extra "
                            f"{', '.join(sorted(extra))} for a "
                            f"{classify(name)}")
    return problems

def check_missing_cross_references(directory):
    """
    Report information missing here that another document has.

    Seats reference venues, events reference venues and performers, and
    contractors are referenced by name: if the value is blank in one
    document but present in another, that is a conflict.

    Args:
        directory (Directory): The user's document directory.

    Returns:
        list: Human-readable problem strings.
    """
    problems = []
    docs = {classify(name): (name, doc)
            for name, doc in directory.documents.items()} # tried to be compact here
    # The above makes a dictionary of tuples with the names and document categories

    # Check venue name conflicts
    venue_names = set()
    if "Venue Description" in docs:
        name, doc = docs["Venue Description"]
        if "venue_name" in getattr(doc, "columns", []):
            venue_names = {_clean(v) for v in doc["venue_name"]}

    # Check seat and schedule conflicts
    for key in ("Seat Sheet", "Event Schedule"):
        if key not in docs:
            continue
        name, doc = docs[key]
        column = "venue" if key == "Seat Sheet" else "venue"
        if "venue" not in getattr(doc, "columns", []):
            continue
        for position, (_, row) in enumerate(doc.iterrows()): # used the _ variable because it's just a throwaway
            venue = _clean(row[column])
            if not venue and venue_names:
                problems.append(
                    f"{name}: row {position} has no venue, but the Venue "
                    "Description lists venues you could reference")
            elif venue and venue_names and venue not in venue_names:
                problems.append(
                    f"{name}: row {position} names venue '{venue}', which "
                    "does not exist in the Venue Description")

    # Check conflicts between schedules and performers
    schedule = docs.get("Event Schedule")
    performers = docs.get("Performer Database")
    if schedule and performers:
        sname, sdoc = schedule
        pname, pdoc = performers
        known = {_clean(v) for v in pdoc["performer"]} \
            if "performer" in getattr(pdoc, "columns", []) else set()
        if "performer_1" in getattr(sdoc, "columns", []):
            for position, (_, row) in enumerate(sdoc.iterrows()):
                for col in ("performer_1", "performer_2"):
                    artist = _clean(row.get(col, ""))
                    if artist and known and artist not in known:
                        problems.append(
                            f"{sname}: row {position} books performer "
                            f"'{artist}', who is missing from the "
                            f"{pname}")

    # If there are any other types of conflicts, they will need to be handled here
    return problems

def check_within_document_arithmetic(directory):
    """
    Run each document's own :meth:`Document.check`. Create problems representing each failure.

    Args:
        directory (Directory): The user's document directory.

    Returns:
        list: Problem strings for every document that fails.
    """
    problems = []
    for name, doc in directory.documents.items():
        if not doc.readable: # if the document is not of a readable type
            problems.append(f"{name}: unreadable file type "
                            f"{doc.file_type}")
            continue
        if not doc.check(verbose=False): # if the document fails an internal check
            doc.check(verbose=True)
            problems.append(f"{name}: failed its internal check (see "
                            "messages above)")
    return problems

def check_between_document_arithmetic(directory):
    """
    Compare numbers that two documents both imply.

    Currently checks that each venue's Seat Sheet seat count per section
    agrees with the section's ``*_seats`` column in the Venue Description
    and that Event Cash Flow totals are internally consistent.

    Args:
        directory (Directory): The user's document directory.

    Returns:
        list: Human-readable problem strings.
    """
    problems = []
    docs = {classify(name): (name, doc)
            for name, doc in directory.documents.items()}
    venue_entry = docs.get("Venue Description")
    seats_entry = docs.get("Seat Sheet")
    if venue_entry and seats_entry:
        vname, vdoc = venue_entry
        sname, sdoc = seats_entry
        counted = {}
        for _, row in sdoc.iterrows():
            key = (_clean(row["venue"]), _clean(row["section"]))
            counted[key] = counted.get(key, 0) + 1
        for _, vrow in vdoc.iterrows():
            venue = _clean(vrow["venue_name"])
            for column in vdoc.columns:
                if not column.endswith("_seats") or column == "total_seats":
                    continue
                code = section_code(_column_tier(column[:-len("_seats")]),
                                    "none")
                claimed = int(_as_float(vrow[column]))
                found = counted.get((venue, code), 0)
                if found and found != claimed:
                    problems.append(
                        f"{venue} section {code}: Venue Description claims "
                        f"{claimed} seats but {sname} lists {found}")
    cash_entry = docs.get("Event Cash Flow")
    if cash_entry:
        cname, cdoc = cash_entry
        if {"unit_amount", "units_transferred", "expense"} <= set(
                getattr(cdoc, "columns", [])):
            out = sum(_as_float(r["unit_amount"])
                      * _as_float(r["units_transferred"])
                      for _, r in cdoc.iterrows()
                      if str(r["expense"]).strip().lower() in ("true", "1"))
            if out <= 0:
                problems.append(f"{cname}: records no positive expenses, so "
                                "expected cash outflow may be wrong")
    return problems

def run_all_checks(directory):
    """
    Execute the four conflict phases in their required order.
    Some checks depend on others, and this appears to be the best order.

    Args:
        directory (Directory): The user's document directory.

    Returns:
        list: Every problem string found, ordered by phase.
    """
    phases = (
        ("Unexpected rows or columns",
         check_unexpected_columns),
        ("Missing information found elsewhere",
         check_missing_cross_references),
        ("Arithmetic errors within documents",
         check_within_document_arithmetic),
        ("Arithmetic errors between documents",
         check_between_document_arithmetic),
    )
    problems = []
    for title, phase in phases:
        print(f"\n-- Checking: {title}")
        found = phase(directory)
        if found:
            for problem in found:
                print(f"  ! {problem}")
                problems.append(problem)
        else:
            print("  ok: no issues found")
    if not problems:
        print("\nAll documents are consistent with each other.")
    else:
        print(f"\n{len(problems)} conflict(s) found; please make edits in "
              "the Edit Specific Document menu.")
    return problems
