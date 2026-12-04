"""Registration, login and logout."""
from typing import Dict, List, Optional

from eshop.exceptions import (AuthenticationError, DuplicateUserError,
                              PermissionDeniedError)
from eshop.models.user import Customer, User
from eshop.models.utils import generate_id
from eshop.storage import Repository


def require_admin(user: User) -> None:
    """Block anyone who is not a logged-in admin."""
    if not (user.is_logged_in and user.can_manage_store()):
        raise PermissionDeniedError("Only a logged-in admin can do this.")


class AuthenticationService:
    """In-memory accounts, stored in a dictionary by username."""

    def __init__(self) -> None:
        """Start with no accounts."""
        self._users: Dict[str, User] = {}
        self.current_user: Optional[User] = None

    def register(self, username: str, email: str, password: str) -> Customer:
        """Create a new customer account."""
        name = username.strip().lower()

        if name in self._users:
            raise DuplicateUserError(f"Username '{name}' is already taken.")

        salt, password_hash = User.create_credentials(password)
        customer = Customer(generate_id("U"), name, email, salt, password_hash)

        self._users[customer.username] = customer
        return customer

    def login(self, username: str, password: str) -> User:
        """Start a session, ending any previous one."""
        user = self._users.get(username.strip().lower())

        if user is None:
            raise AuthenticationError("Invalid username or password.")

        user.login(password)

        if self.current_user and self.current_user is not user:
            self.logout()

        self.current_user = user
        return user

    def logout(self) -> None:
        """End the current session."""
        if self.current_user:
            self.current_user.logout()
            self.current_user = None

    def all_users(self) -> List[User]:
        """Every account."""
        return list(self._users.values())

    def replace_users(self, users: List[User]) -> None:
        """Load a new set of accounts."""
        self.logout()
        self._users = {user.username: user for user in users}

    def export_users(self, admin: User, repository: Repository[User]) -> None:
        """Save all accounts elsewhere."""
        require_admin(admin)
        repository.save(self.all_users())

    def import_users(self, admin: User, repository: Repository[User]) -> None:
        """Replace all accounts from another source."""
        require_admin(admin)
        self.replace_users(repository.load())
