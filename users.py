"""
User objects and the per-user document directory.

A :class:`User` is identified by a :class:`~credentials.Username`; a
:class:`LoggedInUser` additionally carries an email address and password,
and a :class:`Guest` is a user with no documents of their own until they
upload some.  A :class:`Directory` is the folder on disk that holds one
user's documents.
"""
from credentials import Username
from session import user_directory

class User:
    """
    Someone who can log into the program.

    Attributes:
        name (Username): The user's username object.
    """
    def __init__(self, name):
        """
        Initialize the user.

        Args:
            name (Username): The user's username.
        """
        self.name = name

    def __str__(self):
        """Return the user's username."""
        return str(self.name)

    def is_unique(self, sheet):
        """
        Check if multiple users share this username.

        Args:
            sheet (CredentialsSheet): The live credentials sheet.

        Returns:
            bool: True if exactly zero other rows use this username.
        """
        return not sheet.username_taken(str(self.name), exclude=str(self.name))

class LoggedInUser(User):
    """
    A :class:`User` who authenticated with a password.

    Attributes:
        name (Username): The user's username object.
        email (EmailAddress or None): The user's email address, if any.
        password (Password): The user's current password.
    """
    def __init__(self, name, email=None, password=None):
        """
        Initialize the logged-in user.

        Args:
            name (Username): The user's username.
            email (EmailAddress, optional): The user's email address.
            password (Password, optional): The user's password.
        """
        super().__init__(name)
        self.email = email
        self.password = password

    def has_email(self):
        """
        Check whether the user has any email address on file.

        Returns:
            bool: True when an email address is set.
        """
        return self.email is not None and str(self.email) != ""

    def has_unique_email(self, sheet):
        """
        Check whether any other user shares this email address.

        Args:
            sheet (CredentialsSheet): The live credentials sheet.

        Returns:
            bool: True when the email is set and nobody else uses it.
        """
        if not self.has_email():
            return False
        return not sheet.email_taken(str(self.email),
                                     exclude=str(self.name))

class Guest(User):
    """
    A visitor who skips authentication.

    A guest starts with no documents and is sent straight to the View
    Documents Menu to upload their own files.
    """
    def __init__(self):
        """Initialize the guest user with the reserved guest username."""
        super().__init__(Username("guest", privilege="guest"))

class Directory:
    """
    A folder on disk holding one user's documents.

    Attributes:
        path (pathlib.Path): Location of the folder.
        owner (User): The user this directory belongs to.
        documents (dict): Mapping of document name to
            :class:`~documents.Document` found in the folder.
    """
    def __init__(self, owner, path=None):
        """
        Initialize the directory and scan it for documents.

        Args:
            owner (User): The user who owns this directory.
            path (pathlib.Path, optional): Folder to scan; defaults to the
                current user's directory under ``users/``.
        """
        self.owner = owner
        self.path = path if path is not None else user_directory()
        self.documents = {}
        self.refresh()

    def refresh(self):
        """Rescan the folder and rebuild :attr:`documents`."""
        from documents import make_document
        self.documents = {}
        if self.path is None or not self.path.exists():
            return
        for candidate in sorted(self.path.iterdir()):
            if candidate.is_file():
                self.documents[candidate.name] = make_document(
                    candidate, absolute=True)

    def has(self, name):
        """
        Return whether a document name exists in this directory.

        Args:
            name (str): Filename to look up.

        Returns:
            bool: True when the file is present.
        """
        return name in self.documents
