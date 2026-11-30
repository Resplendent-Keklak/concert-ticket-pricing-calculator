"""
Physical-world objects: venues, sections, seats, performers, events.

These classes are built from the user's documents (Venue Description,
Seat Sheet, Event Schedule, Performer Database) and carry the rules the
documents cannot express, such as :meth:`Event.is_valid_event` and the
floor-section removals each event type triggers.
"""
import math
from policies import EVENT_TYPES, SECTION_STANDING_CHARS, SECTION_TIER_CHARS

def row_letters(row_number):
    """
    Convert a 1-based row number into spreadsheet-style letters.

    Row 1 is ``A``, row 26 is ``Z``, row 27 is ``AA``, and so on.

    Args:
        row_number (int): Which row counting from the performer.

    Returns:
        str: Capital letters identifying the row.
    """
    letters = ""
    while row_number > 0:
        row_number, remainder = divmod(row_number - 1, 26) # tuple containing the quotient and remainder of row_number - 1 whe divided by 26
        letters = chr(ord("A") + remainder) + letters # Unicode character at the order of A plus the remainder with the other letter appended
    return letters

def section_code(tier, standing_room):
    """
    Build a two-character section name from tier and standing room.

    Args:
        tier (str): ``"floor"``, ``"tier_1"``, ``"tier_2"``, ``"box"``, or
            ``"nosebleed"`` (``tier_X`` for X >= 3 maps to ``X``).
        standing_room (str): ``"none"``, ``"only"``, or ``"removable"``.

    Returns:
        str: Section code such as ``"FN"`` or ``"1Y"``.
    """
    first = SECTION_TIER_CHARS.get(tier) # get the tier
    if first is None and tier.startswith("tier_"): # add more values to the section code
        first = tier.split("_", 1)[1]
    if first is None: # error if the tier is not known
        raise ValueError(f"unknown tier {tier!r}")
    return first + SECTION_STANDING_CHARS[standing_room] # return final section code

class Seat:
    """
    A single seat in a venue.

    Attributes:
        venue (str): Name of the venue owning the seat.
        section (Section): The section the seat belongs to.
        standing_room (str): ``"only"``, ``"non-removable seats"``, or
            ``"removable seats"``.
        row (str): Row letters; the row closest to the performer is A.
        column (str): Column number as digits.
        aisle_access (bool): Whether the seat touches an aisle.
    """
    def __init__(self, venue, section, standing_room, row, column,
                 aisle_access):
        """
        Initialize the seat.

        Args:
            venue (str): Name of the venue owning the seat.
            section (Section): The section containing the seat.
            standing_room (str): One of the three standing-room values.
            row (str): Row letters, e.g. ``"A"``.
            column (str): Column digits, e.g. ``"10"``.
            aisle_access (bool): Whether the seat has aisle access.
        """
        self.venue = venue
        self.section = section
        self.standing_room = standing_room
        self.row = str(row)
        self.column = str(column)
        self.aisle_access = bool(aisle_access)

    @property # property decorator to make seat_id act like an attribute
    def seat_id(self):
        """str: The seat-name-policy identifier, e.g. ``FN-A10A``."""
        suffix = "A" if self.aisle_access else ""
        return f"{self.section.name}-{self.row}{self.column}{suffix}"

    @property # makes utility act like an attribute
    def utility(self):
        """float: Utility of the seat's section."""
        return self.section.utility

    def __str__(self):
        """Return the seat id."""
        return self.seat_id

class Section:
    """
    A tier/standing-room zone of a venue.

    Attributes:
        name (str): Two-character section code, e.g. ``"1N"``.
        venue (Venue): The venue this section lives in.
        tier (str): ``"floor"``, ``"tier_1"``, ``"box"``, ...
        standing_room (str): ``"none"``, ``"only"``, or ``"removable"``.
        seats (list): :class:`Seat` objects inside the section.
        utility (float): Ratio of this section's utility to a seated
            floor-level spot with no aisle access.
        base_price (float): Base per-seat price used by the formula.
    """
    def __init__(self, name, venue, tier, standing_room, utility=1.0,
                 base_price=0.0):
        """
        Initialize the section.

        Args:
            name (str): Section code such as ``"FN"``.
            venue (Venue): Parent venue.
            tier (str): Which tier the section sits in.
            standing_room (str): Standing-room category.
            utility (float): Relative utility versus floor-level seating.
            base_price (float): Base seat price per seat.
        """
        self.name = name
        self.venue = venue
        self.tier = tier
        self.standing_room = standing_room
        self.seats = []
        self.utility = float(utility)
        self.base_price = float(base_price)

    def __len__(self):
        """Return the number of seats in the section."""
        return len(self.seats)

    def __str__(self):
        """Return the section code."""
        return self.name

class Venue:
    """
    A place that hosts events.

    Attributes:
        name (str): Venue name as spelled in the Venue Description.
        event_support (list): Event categories the venue can host.
        sections (dict): Section code -> :class:`Section`.
    """
    def __init__(self, name, event_support, sections=None):
        """
        Initialize the venue.

        Args:
            name (str): Venue name.
            event_support (list): Categories the venue supports.
            sections (dict, optional): Pre-built sections, empty otherwise.
        """
        self.name = name
        self.event_support = list(event_support)
        self.sections = dict(sections or {})

    def add_section(self, section):
        """Register a section with this venue.

        Args:
            section (Section): Section to add.
        """
        self.sections[section.name] = section

    @property # make total_seats act like an attribute
    def total_seats(self):
        """int: Number of seats across all sections."""
        return sum(len(s) for s in self.sections.values())

    def __str__(self):
        """Return the venue name."""
        return self.name

class Performer:
    """
    A band, artist, or team that appears at events.

    Attributes:
        name (str): Performer name.
        performances (list): Categories the performer can participate in.
        league (str): League name, if any.
        fame (float): Fame multiplier (>= 1) applied to base ticket cost.
        home_venue (str): Most-used venue in the network, if any.
    """
    def __init__(self, name, performances=None, league="", fame=1.0,
                 home_venue=""):
        """
        Initialize the performer.

        Args:
            name (str): Performer name.
            performances (list, optional): Categories they can perform.
            league (str, optional): League affiliation.
            fame (float, optional): Fame multiplier, at least 1.
            home_venue (str, optional): Home venue name within network.
        """
        self.name = name
        self.performances = list(performances or [])
        self.league = league
        self.fame = max(float(fame), 1.0) if fame else 1.0
        self.home_venue = home_venue

    def __str__(self):
        """Return the performer name."""
        return self.name

class Event:
    """
    One scheduled event at a venue.

    Attributes:
        name (str): Event name.
        category (str): ``event_type`` string, e.g.
            ``"performance_concert"``.
        venue (Venue): Venue object hosting the event.
        floor_sections_available (list): Section codes left after applying
            this event type's removal rules.
        performer_1 (Performer or None): Headliner or challenger team.
        performer_2 (Performer or None): Defender in a two-team event.
        contractor (str): Pricing contractor name, if any.
        start (str): ``"%Y-%m-%d %H:%M"`` start time.
        end (str): ``"%Y-%m-%d %H:%M"`` end time.
    """
    def __init__(self, name, category, venue, performer_1=None,
                 performer_2=None, contractor="", start="", end="",
                 floor_sections_available=None):
        """
        Initialize the event.

        Args:
            name (str): Event name.
            category (str): One of the keys in
                :data:`policies.EVENT_TYPES`.
            venue (Venue): Hosting venue (or its name).
            performer_1 (Performer, optional): Headliner/challenger.
            performer_2 (Performer, optional): Defender team.
            contractor (str, optional): Pricing contractor name.
            start (str, optional): Start datetime string.
            end (str, optional): End datetime string.
            floor_sections_available (list, optional): Section codes kept.
        """
        self.name = name
        self.category = category
        self.venue = venue
        self.performer_1 = performer_1
        self.performer_2 = performer_2
        self.contractor = contractor
        self.start = start
        self.end = end
        self.floor_sections_available = list(floor_sections_available or [])

    def is_valid_event(self, known_categories=None, verbose=True):
        """
        Check the event for category and venue errors.

        Verifies the category exists in the policy list, the venue is not
        None (does not exist), and the venue can support an event of that
        category.

        Args:
            known_categories (iterable, optional): Override of the policy
                category set; defaults to :data:`policies.EVENT_TYPES`.
            verbose (bool): Print explanations when True.

        Returns:
            bool: True when the event passes every check.
        """
        categories = set(known_categories or EVENT_TYPES)
        if self.category not in categories:
            if verbose:
                print(f"  x Event '{self.name}' has category "
                      f"'{self.category}', which does not exist.")
            return False
        if self.venue is None:
            if verbose:
                print(f"  x Event '{self.name}' takes place in a venue that "
                      "does not exist.")
            return False
        supported = getattr(self.venue, "event_support", [])
        if self.category not in supported:
            if verbose:
                print(f"  x Venue '{self.venue}' cannot support a "
                      f"'{self.category}' event.")
            return False
        return True

    def removed_sections(self):
        """
        Apply this event type's removal rules to the venue's floor.

        Returns:
            list: Section codes removed from availability when this event
            is opened (e.g. concerts remove half the floor sections,
            rounded up, starting with the first floor sections listed).
        """
        rule = EVENT_TYPES.get(self.category, (None, 0.0))
        target, fraction = rule
        if target is None:
            return []
        venue_sections = list(getattr(self.venue, "sections", {}).values())
        floor = [s for s in venue_sections if s.tier == "floor"]
        tier1 = [s for s in venue_sections if s.tier == "tier_1"]
        if target == "floor":
            count = math.ceil(len(floor) * fraction)
            return [s.name for s in floor[:count]]
        if target == "floor_tier1":
            return [s.name for s in floor] + [s.name for s in tier1]
        if target == "floor_tier1_half":
            return ([s.name for s in floor]
                    + [s.name for s in
                       tier1[:math.ceil(len(tier1) / 2)]])
        return []

    def __str__(self):
        """Return the event name."""
        return self.name
