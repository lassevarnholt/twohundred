"""Availability claimer.

The check accounts ask the API if the name is free. As soon as the name is free,
the claim accounts change their name to it. The tool stops after the first
successful claim.
"""

import threading
import os

from account_manager import AccountManager
from account_models import AccountType
from logger import log


class AvailabilityClaimer:
    """Checks one name until it is free and then claims it."""

    def __init__(self, name: str):
        # Set when the claim is done or when the tool must stop
        self._stop_event = threading.Event()

        self.running = False
        self.name = name

        account_manager = AccountManager()
        account_manager.load_accounts()

        self.claim_accounts = account_manager.claim_accounts
        self.check_accounts = account_manager.check_accounts

        AvailabilityClaimer.create_log_dir()

        # Only one check thread may start the claim
        self._claim_lock = threading.Lock()

        self.start()

    def start(self) -> bool:
        """Starts the claim loop if the accounts are valid."""

        if self.running:
            log("INFO", "Claimer has already been started.")
            return False

        if not self.account_check():
            return False

        self.running = True
        self.claim_loop()
        return True

    def stop(self) -> None:
        """Stops the claim loop after the claim is done."""
        self._stop_event.set()
        log("INFO", "Claimer is stopping.")

    def safe_claim_name(self, account):
        """Changes the name of one account. A crash in a thread is only logged."""
        try:
            account.api.change_name(self.name)
        except Exception as e:
            log("ERROR", f"Claim thread crashed for {account.account_details.email}: {e}")

    def claim(self) -> None:
        """Starts the name change on all claim accounts."""
        log("INFO", f"Trying to claim {self.name}.")
        threads = []

        for account in self.claim_accounts:
            # An account without a name needs fewer requests than one with a name
            if account.account_details.account_type == AccountType.CLAIMED:
                attempts = 3
            else:
                attempts = 2

            for _ in range(attempts):
                t = threading.Thread(target=self.safe_claim_name, args=(account,))
                threads.append(t)
                t.start()

            # Wait until the requests of this account are finished
            for t in threads:
                t.join(timeout=10)
        return

    @staticmethod
    def create_log_dir():
        """Creates the logs folder if it does not exist."""
        if not os.path.exists("logs"):
            os.makedirs("logs")

    def account_check(self) -> bool:
        """Returns True when both account lists have at least one account."""
        if not self.claim_accounts:
            log("ERROR", "No claiming accounts yet.")
            return False

        elif not self.check_accounts:
            log("ERROR", "Not enough checking accounts yet.")
            return False
        return True

    def check(self, account):
        """Checks the name once. If it is free, starts the claim and stops the loop."""
        if account.api.is_name_available(self.name):
            with self._claim_lock:
                # A second thread must not start the claim again
                if self.running:
                    self.claim()
                    self.stop()

    def safe_check(self, account):
        """Runs one check. A crash in a thread is only logged."""
        try:
            self.check(account)
        except Exception as e:
            log("ERROR", f"Check thread crashed: {e}")

    def claim_loop(self) -> None:
        """Checks the name again and again with all check accounts."""
        log("INFO", "Claimer is running.\n")

        while not self._stop_event.is_set():
            # Spread the checks of all accounts over 16 seconds
            wait_time = 16 / len(self.check_accounts)

            for account in self.check_accounts:
                threading.Thread(target=self.safe_check, args=(account,)).start()
                self._stop_event.wait(timeout=wait_time)

        log("INFO", "Claimer has stopped.")
