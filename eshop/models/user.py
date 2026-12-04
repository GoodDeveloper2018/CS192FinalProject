"""User class hierarchy."""
import hashlib
import secrets
from abc import abstractmethod
from typing import Any, Dict, Tuple

from eshop.exceptions import AuthenticationError, ValidationError
from eshop.models.cart import Cart
from eshop.models.utils import Serializable, is_email, require_text

MIN_PASSWORD_LENGTH = 6
HASH_ITERATIONS = 100_000


def hash_password(password: str, salt: str) -> str:
    """Salted PBKDF2 hash, so plain passwords are never kept."""
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), HASH_ITERATIONS)

    return digest.hex()


class User(Serializable):
    """Base class for anyone with an account."""

    ROLE = ""

    def __init__(self, user_id: str, username: str, email: str, salt: str, password_hash: str) -> None:
        """Create a user from stored credentials."""
        self._user_id = user_id
        self._username = require_text(username, "Username").lower()
        self.email = email

        self._salt = salt
        self._password_hash = password_hash
        self._logged_in = False

    @staticmethod
    def create_credentials(password: str) -> Tuple[str, str]:
        """Return a new salt and hash for a password."""
        if len(password) < MIN_PASSWORD_LENGTH:
            raise ValidationError(f"Password needs at least {MIN_PASSWORD_LENGTH} characters.")

        salt = secrets.token_hex(16)
        return salt, hash_password(password, salt)

    @property
    def user_id(self) -> str:
        """Read-only identifier."""
        return self._user_id

    @property
    def username(self) -> str:
        """Read-only login name."""
        return self._username

    @property
    def email(self) -> str:
        """Contact address."""
        return self._email

    @email.setter
    def email(self, value: str) -> None:
        """Change the address."""
        if not is_email(value):
            raise ValidationError("Email address is not valid.")

        self._email = value

    @property
    def is_logged_in(self) -> bool:
        """True while a session is open."""
        return self._logged_in

    def login(self, password: str) -> None:
        """Open a session if the password is correct."""
        if hash_password(password, self._salt) != self._password_hash:
            raise AuthenticationError("Invalid username or password.")

        self._logged_in = True

    def logout(self) -> None:
        """Close the session."""
        self._logged_in = False

    @abstractmethod
    def can_manage_store(self) -> bool:
        """Whether this account may edit products and stock."""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to a JSON-ready dictionary."""
        return {
            "role": self.ROLE,
            "user_id": self.user_id,
            "username": self.username,
            "email": self.email,
            "salt": self._salt,
            "password_hash": self._password_hash,
        }

    def __str__(self) -> str:
        """Name and role."""
        return f"{self.username} ({self.ROLE})"


class Customer(User):
    """A shopper with a cart."""

    ROLE = "customer"

    def __init__(self, user_id: str, username: str, email: str, salt: str, password_hash: str) -> None:
        """Create the account along with an empty cart."""
        super().__init__(user_id, username, email, salt, password_hash)
        self.cart = Cart()

    def can_manage_store(self) -> bool:
        """Shoppers have no management rights."""
        return False


class Admin(User):
    """A staff account."""

    ROLE = "admin"

    def can_manage_store(self) -> bool:
        """Staff can manage the store."""
        return True
