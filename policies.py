"""
Central home for the string policies used across the program.

This module holds the regular expressions, character sets, and constants
that define what a valid username, email address, password, section name,
seat name, or event category looks like.  Keeping them in one place lets
the :mod:`credentials` and :mod:`seating` modules validate against the
same rules.
"""
import re

# ---------------------------------------------------------------------------
# Username policy
# ---------------------------------------------------------------------------

#: Usernames start with a lowercase letter and continue with lowercase
#: letters, digits, or underscores; at least three characters long.
USERNAME_PATTERN = re.compile(r"^[a-z][a-z0-9_]{2,}$")

#: The only username allowed to contain the string "admin".
ADMIN_USERNAME = "admin"

#: Placeholder patterns the team will expand before submission.  Any
#: match means the username must be rejected with a warning.
OFFENSIVE_PATTERNS = [
    re.compile(
        r"\b(f+u+c+k+(ed|ing|er)?|sh+i+t+(ed)?|a+s+s+h+o+l+e?"
        r"|d+u+c+k+(ed)?|b+i+t+c+h+(ed)?|c+r+a+p+p+y?"
        r"|p+i+s+s+y?|w+a+n+k+e*r?)\b",
        re.IGNORECASE),
]

# ---------------------------------------------------------------------------
# Password policy
# ---------------------------------------------------------------------------

PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_LENGTH = 120
PASSWORD_LOWERCASE = re.compile(r"[a-z]")
PASSWORD_UPPERCASE = re.compile(r"[A-Z]")
PASSWORD_DIGIT = re.compile(r"[0-9]")
PASSWORD_SPECIAL = re.compile(r"[!@#$%^&*()_+\-=\[\]{}|;:\'\",.<>/?`~\\]")

# ---------------------------------------------------------------------------
# Email policy
# ---------------------------------------------------------------------------

EMAIL_LOCAL_MAX = 64
EMAIL_DOMAIN_MAX = 255
EMAIL_DOMAIN_LABEL_MAX = 63
EMAIL_TOTAL_MAX = 256
EMAIL_ALLOWED_SPECIALS = set(".!#$%&'*+-/=?^_`{|}~")

# ---------------------------------------------------------------------------
# Event / venue policy
# ---------------------------------------------------------------------------

#: Every category an event may declare, mapped to how it removes floor
#: (and tier) seating when the schedule is opened in the program.
EVENT_TYPES = {
    "performance_concert": ("floor", 0.5),
    "performance_dance": (None, 0.0),
    "performance_opera": (None, 0.0),
    "performance_orchestra": (None, 0.0),
    "performance_theater": ("floor", 0.25),
    "sport_baseball": ("floor", 1.0),
    "sport_basketball": ("floor", 1.0),
    "sport_cricket": ("floor", 1.0),
    "sport_football": ("floor", 1.0),
    "sport_hockey": ("floor_tier1", 1.0),
    "sport_martial_arts": ("floor", 1.0),
    "sport_rugby": ("floor", 1.0),
    "sport_soccer": ("floor", 1.0),
    "sport_tennis": ("floor", 1.0),
    "sport_track": ("floor_tier1_half", 1.0),
    "sport_volleyball": ("floor", 1.0),
}

#: First character of a section name, keyed by tier.
SECTION_TIER_CHARS = {
    "floor": "F",
    "tier_1": "1",
    "tier_2": "2",
    "box": "B",
    "nosebleed": "N",
}

#: Second character of a section name, keyed by standing-room status.
SECTION_STANDING_CHARS = {
    "none": "N",
    "only": "Y",
    "removable": "F",
}

#: Standing-room values as spelled in a Seat Sheet.
STANDING_ROOM_VALUES = ("only", "non-removable seats", "removable seats")

# ---------------------------------------------------------------------------
# Pricing policy
# ---------------------------------------------------------------------------

#: Prices no reasonable consumer pays; used as the "unavailable" default.
DEFAULT_SEAT_PRICE = 999999.99

#: Floating safety/contingency factor applied to section base prices.
SAFETY_MARGIN = 0.20
