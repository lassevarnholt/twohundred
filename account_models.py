"""Data models that the tools pass around."""

from enum import Enum
import datetime
from dataclasses import dataclass


class AccountType(Enum):
    """Says if an account already has a Minecraft name."""

    CLAIMED = "CLAIMED"       # The account has a name
    UNCLAIMED = "UNCLAIMED"   # The account has no name yet


@dataclass
class RawAccount:
    """Account as it is written in the account files."""

    email: str
    password: str


@dataclass
class AccountDetails:
    """Account after a successful login."""

    email: str
    password: str

    access_token: str
    access_token_expiration: datetime.datetime
    account_is_active: bool

    account_type: AccountType
