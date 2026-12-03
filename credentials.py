"""
Credential classes: usernames, email addresses, and passwords.

Every login string the program touches is wrapped in a :class:`Credential`
subclass so the same policy checks (:meth:`Credential.looks_like_username`,
:meth:`Credential.looks_like_email`, :meth:`Credential.looks_like_password`)
and the same failure printer (:meth:`Credential.fail_print`) apply in the
Login Menu, the Create New Account Menu, and the admin user-management
menus.
"""
from policies import (
    ADMIN_USERNAME,
    EMAIL_ALLOWED_SPECIALS,
    EMAIL_DOMAIN_LABEL_MAX,
    EMAIL_DOMAIN_MAX,
    EMAIL_LOCAL_MAX,
    EMAIL_TOTAL_MAX,
    OFFENSIVE_PATTERNS,
    PASSWORD_DIGIT,
    PASSWORD_LOWERCASE,
    PASSWORD_MAX_LENGTH,
    PASSWORD_MIN_LENGTH,
    PASSWORD_SPECIAL,
    PASSWORD_UPPERCASE,
    USERNAME_PATTERN,
) # these are helpful to make sure checks occur properly

#: Characters always allowed in the local part of an email address.
EMAIL_LOCAL_ALLOWED = set(
    "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")
EMAIL_LOCAL_ALLOWED |= EMAIL_ALLOWED_SPECIALS

class Credential:
    """
    A validated login string (username, email, or password).

    Attributes:
        value (str): The raw string the credential was built from.
    """
    def __init__(self, value):
        """
        Initialize the credential.

        Args:
            value (str): The string this credential represents.
        """
        self.value = str(value)

    def __str__(self):
        """Return the credential's raw string. This is needed for some checks."""
        return self.value

    def __repr__(self):
        """
        Return a developer-friendly representation.

        This will not be needed in the program but is good for debugging.
        """
        return f"{self.__class__.__name__}({self.value!r})"

    @staticmethod # I learned how to use decorators. This decorator marks the method as belonging to the Credential namespace, which helps avoid needing to write self as part of the first line of the definition. I use it repeatedly throughout the program.
    def fail_print(value, policy, reason):
        """
        Print why a credential does not follow a specific policy.

        Args:
            value (str): The offending entry.
            policy (str): Human name of the policy, e.g. ``"username"``.
            reason (str): The specific rule that failed.
        """
        print(f'  x "{value}" is not a valid {policy}: {reason}.')

    @staticmethod
    def looks_like_username(value, sheet=None, verbose=True):
        """
        Check whether a string follows the username policy.

        Args:
            value (str): Candidate username.
            sheet (CredentialsSheet, optional): When given, uniqueness is
                checked against the sheet's usernames as well.
            verbose (bool): Print failures when True.

        Returns:
            bool: True if the string is a valid, (optionally) unique username.
        """
        ok = True
        if not isinstance(value, str) or not value:
            if verbose:
                Credential.fail_print(value, "username", "it is empty")
            return False
        if ADMIN_USERNAME in value and value != ADMIN_USERNAME:
            if verbose:
                Credential.fail_print(
                    value, "username",
                    "it contains the reserved string 'admin'")
            return False
        if not USERNAME_PATTERN.match(value):
            if verbose:
                Credential.fail_print(
                    value, "username",
                    "usernames must start with a lowercase letter, contain "
                    "only lowercase letters, digits, or underscores, and be "
                    "at least three characters long")
            return False
        for pattern in OFFENSIVE_PATTERNS:
            if pattern.search(value):
                if verbose:
                    Credential.fail_print(
                        value, "username",
                        "it matches an offensive-term pattern; please choose "
                        "another")
                return False
        if sheet is not None and sheet.username_taken(value):
            if verbose:
                Credential.fail_print(value, "username", "it is already taken")
            return False
        return ok

    @staticmethod
    def looks_like_email(value, verbose=True):
        """
        Check whether a string follows the email address policy.

        Args:
            value (str): Candidate email address.
            verbose (bool): Print failures when True.

        Returns:
            bool: True if the string is a valid email address.
        """
        def fail(reason):
            if verbose:
                Credential.fail_print(value, "email address", reason)
            return False

        if not isinstance(value, str) or value == "":
            return fail("it is empty")
        if len(value) > EMAIL_TOTAL_MAX:
            return fail(f"it is longer than {EMAIL_TOTAL_MAX} characters")
        if value.count("@") != 1:
            return fail("it must contain exactly one '@' symbol")
        local, domain = value.split("@")
        if not 1 <= len(local) <= EMAIL_LOCAL_MAX:
            return fail("the local part must be between 1 and "
                        f"{EMAIL_LOCAL_MAX} characters")
        if local[0] in ".@":
            return fail("the local part cannot start with a period or '@'")
        if ".." in value:
            return fail("it contains consecutive periods")
        if not (1 <= len(domain) <= EMAIL_DOMAIN_MAX):
            return fail(f"the domain must be 1-{EMAIL_DOMAIN_MAX} characters")
        if domain[0] == "." or domain[-1] == ".":
            return fail("the domain cannot start or end with a period")
        if "." not in domain:
            return fail("the domain must contain a period before the TLD")
        for label in domain.split("."):
            if not (1 <= len(label) <= EMAIL_DOMAIN_LABEL_MAX):
                return fail(f"the domain label '{label}' must be "
                            f"1-{EMAIL_DOMAIN_LABEL_MAX} characters")
            if label[0] == "-" or label[-1] == "-":
                return fail(f"the domain label '{label}' cannot start or end "
                            "with a hyphen")
        tld = domain.rsplit(".", 1)[1]
        if tld.endswith("."):
            return fail("the top-level domain cannot end with a period")
        if any(char.isspace() for char in value):
            return fail("spaces and tabs must be quoted")
        if local.startswith('"') and local.endswith('"'):
            inner = local[1:-1]
            if not set(inner) <= EMAIL_LOCAL_ALLOWED:
                return fail("it contains disallowed characters")
        else:
            if not set(local) <= EMAIL_LOCAL_ALLOWED:
                return fail("it contains disallowed characters")
        return True

    @staticmethod
    def looks_like_password(value, verbose=True):
        """
        Check whether a string follows the password policy.

        Args:
            value (str): Candidate password (case sensitive).
            verbose (bool): Print failures when True.

        Returns:
            bool: True if the string satisfies every password rule.
        """
        def fail(reason):
            if verbose:
                Credential.fail_print(value, "password", reason)
            return False

        if not isinstance(value, str):
            return fail("it is not a string")
        if len(value) < PASSWORD_MIN_LENGTH:
            return fail(f"it is shorter than {PASSWORD_MIN_LENGTH} characters")
        if len(value) > PASSWORD_MAX_LENGTH:
            return fail(f"it is longer than {PASSWORD_MAX_LENGTH} characters")
        if not PASSWORD_LOWERCASE.search(value):
            return fail("it has no lowercase letter")
        if not PASSWORD_UPPERCASE.search(value):
            return fail("it has no uppercase letter")
        if not PASSWORD_DIGIT.search(value):
            return fail("it has no number")
        if not PASSWORD_SPECIAL.search(value):
            return fail("it has no regular special character "
                        "(!@#$%^&*()_+-=[]{}|;:'\",.<>/?`~\\)")
        return True

    @staticmethod
    def passwords_match(first, second, verbose=True):
        """
        Check that the two sign-up password entries match exactly.

        Args:
            first (str): The initial password entry.
            second (str): The confirmation entry.
            verbose (bool): Print a failure note when True.

        Returns:
            bool: True when the entries are identical.
        """
        if first != second:
            if verbose:
                print("  x The passwords do not match; both entries must be "
                      "identical (case sensitive).")
            return False
        return True

class Username(Credential):
    """
    A login name plus its privilege level.

    Attributes:
        value (str): The username string.
        privilege (str): ``"normal"``, ``"guest"``, or ``"admin"``.
    """
    def __init__(self, value, privilege="normal"):
        """
        Initialize the username.

        Args:
            value (str): The username string.
            privilege (str): One of ``"normal"``, ``"guest"``, or
                ``"admin"``.
        """
        super().__init__(value)
        self.privilege = privilege

    def is_guest(self):
        """
        Check whether this is the reserved guest user.

        Returns:
            bool: True when the privilege is ``"guest"``.
        """
        return self.privilege == "guest"

    def is_admin(self):
        """
        Check whether this is the administrator user.

        Returns:
            bool: True when the privilege is ``"admin"``.
        """
        return self.privilege == "admin"

class EmailAddress(Credential):
    """
    An email address split into its parts.

    Attributes:
        value (str): The full email address.
        username (str): The local part before the ``@``.
        domain (str): Everything after the ``@``.
        tld (str): The text after the last period.
    """
    def __init__(self, value):
        """
        Initialize the email address and parse its parts.

        Args:
            value (str): The full email address string.
        """
        super().__init__(value)
        if "@" in self.value:
            self.username, self.domain = self.value.split("@", 1)
            self.tld = self.domain.rsplit(".", 1)[-1] if "." in self.domain \
                else ""
        else:
            self.username = self.value
            self.domain = ""
            self.tld = ""

class Password(Credential):
    """
    A user's (case sensitive) password.
    This class is minimal because it doesn't need anything that Credential doesn't have.
    """
