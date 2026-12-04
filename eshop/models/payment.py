"""Payment methods (Strategy pattern). No real money moves."""
import re
import uuid
from abc import ABC, abstractmethod
from typing import NamedTuple

from eshop.exceptions import PaymentError
from eshop.models.utils import EMAIL_PATTERN


class PaymentResult(NamedTuple):
    """Outcome of a payment attempt."""

    success: bool
    message: str
    transaction_id: str = ""


class Payment(ABC):
    """Common interface for payment methods."""

    METHOD_NAME = ""

    def process(self, amount: float) -> PaymentResult:
        """Check the details, then try to charge the amount."""
        self.validate()

        if self.is_declined():
            return PaymentResult(False, f"The {self.METHOD_NAME} payment was declined.")

        return PaymentResult(True, f"Charged ${amount:.2f}.",
                             f"TX-{uuid.uuid4().hex[:10]}")

    @abstractmethod
    def validate(self) -> None:
        """Raise PaymentError if the details are badly formed."""

    @abstractmethod
    def is_declined(self) -> bool:
        """Simulate the provider turning the payment down."""


class CreditCardPayment(Payment):
    """Card payment. Numbers ending in 0000 are declined."""

    METHOD_NAME = "credit card"

    def __init__(self, card_number: str, expiry: str, cvv: str) -> None:
        """Keep the card details in memory only."""
        self._card_number = card_number.replace(" ", "")
        self._expiry = expiry
        self._cvv = cvv

    def validate(self) -> None:
        """Check the format of each field."""
        checks = (
            (r"\d{16}", self._card_number, "Card number must be 16 digits."),
            (r"(0[1-9]|1[0-2])/\d{2}", self._expiry, "Expiry must be MM/YY."),
            (r"\d{3}", self._cvv, "CVV must be 3 digits."),
        )

        for pattern, value, message in checks:
            if not re.fullmatch(pattern, value):
                raise PaymentError(message)

    def is_declined(self) -> bool:
        """Test cards ending in 0000 fail."""
        return self._card_number.endswith("0000")


class PayPalPayment(Payment):
    """PayPal payment. Addresses starting with 'declined' are rejected."""

    METHOD_NAME = "PayPal"

    def __init__(self, email: str, password: str) -> None:
        """Keep the login details in memory only."""
        self._email = email.lower()
        self._password = password

    def validate(self) -> None:
        """Check the login details."""
        if not EMAIL_PATTERN.fullmatch(self._email):
            raise PaymentError("PayPal email is not valid.")

        if len(self._password) < 6:
            raise PaymentError("PayPal password is too short.")

    def is_declined(self) -> bool:
        """Test accounts starting with 'declined' fail."""
        return self._email.startswith("declined")
