"""
Build the object world (venues, seats, performers, events) from docs.

The user's directory holds spreadsheets; this module turns them into the
:class:`~seating.Venue`, :class:`~seating.Section`, :class:`~seating.Seat`,
:class:`~seating.Performer`, and :class:`~seating.Event` objects the
pricing and conflict menus operate on.
"""
from documents import classify
from seating import Event, Performer, Section, Seat, Venue, section_code

def _clean(value):
    """
    Return a stripped string for NaN/None input.

    Args:
        value (object): Raw cell value.

    Returns:
        str: The value stripped, or ``""`` when null.
    """
    if value is None:
        return ""
    text = str(value).strip()
    return "" if text.lower() == "nan" else text

def _as_bool(value):
    """
    Interpret a cell as a boolean.

    Args:
        value (object): Raw cell value.

    Returns:
        bool: True when the text reads as true.
    """
    return _clean(value).lower() in ("true", "1", "yes")

def _as_float(value, default=0.0):
    """
    Interpret a cell as a float.

    Args:
        value (object): Raw cell value.
        default (float): Fallback for blank/invalid cells.

    Returns:
        float: Parsed number or the default.
    """
    try:
        text = _clean(value)
        return float(text) if text else default
    except ValueError:
        return default

def find_document(directory, category):
    """
    Return the first document in a directory matching a category.

    Args:
        directory (Directory): User directory to search.
        category (str): Category from :func:`documents.classify`.

    Returns:
        Document or None: The matching document if present.
    """
    for name, document in directory.documents.items():
        if classify(name) == category:
            return document
    return None

def build_venues(venue_doc, seat_doc=None):
    """
    Construct Venue/Section/Seat objects from the two documents.

    Args:
        venue_doc (VenueDescription): Venue spreadsheet.
        seat_doc (SeatSheet, optional): Individual seat spreadsheet.

    Returns:
        dict: Venue name -> :class:`~seating.Venue`.
    """
    venues = {}
    if venue_doc is None:
        return venues
    for _, row in venue_doc.iterrows():
        support = [s.strip() for s in _clean(row["event_support"]).split(",")
                   if s.strip()]
        venue = Venue(_clean(row["venue_name"]), support)
        for column in venue_doc.columns:
            if column.endswith("_seats") and column != "total_seats":
                stem = column[:-len("_seats")]
                tier = _column_tier(stem)
                utility = _as_float(row.get(f"{stem}_utility"), 1.0)
                price = _as_float(row.get(f"{stem}_price"), 0.0)
                code = section_code(tier, "none")
                section = Section(code, venue, tier, "none", utility,
                                  price)
                venue.add_section(section)
        venues[venue.name] = venue
    if seat_doc is not None:
        for _, row in seat_doc.iterrows():
            venue = venues.get(_clean(row["venue"]))
            if venue is None:
                continue
            section = venue.sections.get(_clean(row["section"]))
            if section is None:
                section = Section(_clean(row["section"]), venue, "floor",
                                  "none")
                venue.add_section(section)
            section.seats.append(Seat(
                venue.name, section, _clean(row["standing_room"]),
                _clean(row["row"]), _clean(row["column"]),
                _as_bool(row["aisle_access"])))
    return venues

def _column_tier(stem):
    """
    Derive a tier name from a ``*_seats`` column stem.

    Args:
        stem (str): Column stem such as ``"floor"`` or ``"tier_1"``.

    Returns:
        str: A tier key understood by :func:`seating.section_code`.
    """
    lowered = stem.lower()
    if lowered.startswith("tier"):
        parts = lowered.replace("-", "_").split("_")
        number = parts[1] if len(parts) > 1 else "1"
        return f"tier_{number}"
    return lowered

def build_performers(performer_doc):
    """
    Construct Performer objects from the Performer Database.

    Args:
        performer_doc (PerformerDatabase): Performer spreadsheet.

    Returns:
        dict: Performer name -> :class:`~seating.Performer`.
    """
    performers = {}
    if performer_doc is None:
        return performers
    for _, row in performer_doc.iterrows():
        acts = [p.strip() for p in _clean(row["performances"]).split(",")
                if p.strip()]
        performer = Performer(_clean(row["performer"]), acts,
                              _clean(row.get("league", "")),
                              _as_float(row.get("fame"), 1.0),
                              _clean(row.get("home_venue", "")))
        performers[performer.name] = performer
    return performers

def build_events(schedule_doc, venues, performers):
    """
    Construct Event objects from the Event Schedule.

    Args:
        schedule_doc (EventSchedule): Schedule spreadsheet.
        venues (dict): Venue name -> :class:`~seating.Venue`.
        performers (dict): Performer name -> :class:`~seating.Performer`.

    Returns:
        list: All :class:`~seating.Event` objects in schedule order.
    """
    events = []
    if schedule_doc is None:
        return events
    for _, row in schedule_doc.iterrows():
        venue = venues.get(_clean(row["venue"]))
        sections = [s.strip()
                    for s in _clean(row["floor_sections_available"]).split(",")
                    if s.strip()]
        event = Event(
            _clean(row["event_name"]), _clean(row["event_type"]), venue,
            performers.get(_clean(row["performer_1"])),
            performers.get(_clean(row["performer_2"])),
            _clean(row.get("contractor", "")), _clean(row["event_start"]),
            _clean(row["event_end"]), sections)
        events.append(event)
    return events

def build_world(directory):
    """
    Construct the whole object world for one user's directory.

    Args:
        directory (Directory): The user's document directory.

    Returns:
        dict: Keys ``venues``, ``performers``, ``events``, and the raw
        documents used, all possibly empty.
    """
    venue_doc = find_document(directory, "Venue Description")
    seat_doc = find_document(directory, "Seat Sheet")
    performer_doc = find_document(directory, "Performer Database")
    schedule_doc = find_document(directory, "Event Schedule")
    venues = build_venues(venue_doc, seat_doc)
    performers = build_performers(performer_doc)
    events = build_events(schedule_doc, venues, performers)
    return {
        "venues": venues,
        "performers": performers,
        "events": events,
        "venue_doc": venue_doc,
        "seat_doc": seat_doc,
        "performer_doc": performer_doc,
        "schedule_doc": schedule_doc,
        "cash_flow_doc": find_document(directory, "Event Cash Flow"),
        "fee_table_doc": find_document(directory,
                                       "Pricing Contractor Fee Table"),
        "card_fees_doc": find_document(
            directory, "Accepted Credit Card Fees Sheet"),
    }
