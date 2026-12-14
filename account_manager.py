"""Reads the account files and logs in to every account."""

from __future__ import annotations

from time import sleep

from account_models import RawAccount

from logger import log

from authentication import Authentication
from api_calls import ApiCalls

# One line per account: email:password
checker_account_file = "accounts/check_accounts.txt"
claim_account_file = "accounts/claim_accounts.txt"

# Seconds to wait between two logins, so the login service does not block us
LOGIN_DELAY = 30


class AccountManager:
    """Reads both account files and returns ready-to-use accounts."""

    def __init__(self):
        self.account_count = 0

        self.check_accounts = []
        self.claim_accounts = []

    def load_accounts(self):
        """Logs in to all accounts, one after the other, and keeps them in two lists."""
        log("INFO", "Loading accounts...")

        accounts = self.read_accounts()

        for account_type, account_list in accounts.items():
            for i, raw_account in enumerate(account_list):
                # The login happens inside the Account constructor
                full_account: Account = Account(raw_account)

                if account_type == "check_accounts":
                    self.check_accounts.append(full_account)
                elif account_type == "claim_accounts":
                    self.claim_accounts.append(full_account)

                # Wait before the next login, but not after the last one
                if i < len(account_list) - 1:
                    sleep(LOGIN_DELAY)

        self.all_accounts = self.check_accounts + self.claim_accounts

    def read_accounts(self) -> dict[str, list[RawAccount]]:
        """Reads both account files and returns the raw accounts."""

        with open(checker_account_file, encoding="utf-8") as file:
            lines = file.read().splitlines()
            checker_accounts = self.extract_data(lines)

        with open(claim_account_file, encoding="utf-8") as file:
            lines = file.read().splitlines()
            claimer_accounts = self.extract_data(lines)

        self.account_count = len(checker_accounts) + len(claimer_accounts)

        return {"check_accounts": checker_accounts, "claim_accounts": claimer_accounts}

    def extract_data(self, lines) -> list[RawAccount]:
        """Turns text lines like 'email:password' into RawAccount objects."""
        accounts = []
        for line in lines:
            if line:
                line = line.split(':')
                accounts.append(RawAccount(
                    email=line[0],
                    password=line[1],
                ))
        return accounts


class Account:
    """One account: its login data, its tokens and its API connection."""

    def __init__(self, raw: RawAccount):
        self.raw_account_details = raw
        self.account_details = self.authenticate()

        # One session per account, so the bearer token is sent with each request
        self.api = ApiCalls(self)

    def authenticate(self):
        """Logs in and returns the account details with the bearer token."""
        return Authentication.auth(self.raw_account_details)

    def reauthenticate(self):
        """Logs in again when the bearer token is old."""
        self.account_details = Authentication.reauth(self.account_details)
