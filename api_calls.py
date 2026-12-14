"""Sends the Minecraft API requests for one account."""

from __future__ import annotations

import requests
from config_loader import Config
from logger import log
from account_models import AccountDetails, AccountType

# API endpoints of the Minecraft services
change_name_url = "https://api.minecraftservices.com/minecraft/profile"
set_name_url = "https://api.minecraftservices.com/minecraft/profile/name/%name%"
name_available_url = f"https://api.minecraftservices.com/minecraft/profile/name/%name%/available"
change_skin_url = "https://api.minecraftservices.com/minecraft/profile/skins/"


class ApiCalls:
    """All requests for one account. The bearer token is set once per session."""

    def __init__(self, account: AccountDetails):
        self.account = account

        self.connection = requests.Session()
        self.connection.headers.update(
            {"Authorization": f"Bearer {self.account.account_details.access_token}", "Accept": "application/json"}
        )

        # Send all requests directly, never through a proxy from the environment
        self.connection.trust_env = False

    def change_name(self, name: str) -> bool:
        """Claims the name. Returns True when the claim worked."""
        log("INFO", f"[{self.account.account_details.email}] Trying to change account name to {name}")

        if self.account.account_details.account_type == AccountType.CLAIMED:
            resp = self.changename_setname(name)
        else:
            resp = self.changename_prename(name)

        success = self.namechange_handling(resp, name)
        if success:
            # Only the winning account gets the skin and the message
            self.change_skin()
            self.discord_notification(name)
        return success

    def changename_prename(self, name: str) -> requests.Response:
        """Name change for an account that has no name yet."""
        data = {"profileName": name}
        return self.connection.post(change_name_url, json=data)

    def changename_setname(self, name: str) -> requests.Response:
        """Name change for an account that already has a name."""
        return self.connection.put(set_name_url.replace("%name%", name))

    def is_name_available(self, name: str) -> bool:
        """Asks the API if the name is free."""
        url = name_available_url.replace("%name%", name)

        resp = self.connection.get(url)

        log("DEBUG", f"[{self.account.account_details.email}] received {resp.status_code}.")
        success = self.namecheck_handling(resp, name)

        return success

    def change_skin(self) -> bool:
        """Puts the skin from the config on the account. Returns True on success."""
        skin_url = Config.get_skin_url()
        skin_variant = Config.get_skin_variant()

        return self.connection.post(
            change_skin_url,
            json={"variant": skin_variant, "url": skin_url},
            ).status_code == 200

    def namecheck_handling(self, response: requests.Response, name: str) -> bool:
        """Reads the answer of the availability check. True means the name is free."""
        if response.status_code == 401:
            # The bearer token is empty or old, log in again
            self.bearer_token_invalid()
            return False
        status = response.json().get("status", "")
        if status == "AVAILABLE":
            log("SUCCESS", f"{name} is available.")
            return True
        return False

    def namechange_handling(self, response: requests.Response, name: str) -> bool:
        """Reads the answer of the name change, logs it and returns True on success."""
        match response.status_code:
            case 200: # Name was changed
                log("SUCCESS", f"{name} was successfully claimed by [{self.account.account_details.email}]", log_to_file=True, file_path=f"logs/{name}.txt")
                return True
            case 401: # Bearer token expired
                self.bearer_token_invalid()
                log("ERROR", f"[{self.account.account_details.email}] Bearer token expired.", log_to_file=True, file_path=f"logs/{name}.txt")
                return False
            case 403: # Name is still used (AccountType:Claimed)
                log("INFO", f"[{self.account.account_details.email}] Duplicate", log_to_file=True, file_path=f"logs/{name}.txt")
                return False
            case 400: # Name is still used (AccountType:Unclaimed)
                log("INFO", f"[{self.account.account_details.email}] Duplicate", log_to_file=True, file_path=f"logs/{name}.txt")
                return False
            case 429: # Ratelimit
                log("ERROR", f"[{self.account.account_details.email}] Ratelimited", log_to_file=True, file_path=f"logs/{name}.txt")
                return False
            case _:  # hm
                log("ERROR", f" ??? {response.status_code}")
                return False

    def bearer_token_invalid(self):
        """Logs in again and keeps the old token if the login fails."""
        try:
            self.account.reauthenticate()
        except Exception as e:
            log("ERROR", f"Failed to reauthenticate: {e}")

    def discord_notification(self, name: str):
        """Sends the success message with the skin picture to Discord."""
        uuid = self.get_uuid_from_username(name)
        webhook = Config.get_discord_webhook_url()

        if not webhook:
            log("ERROR", "Discord webhook URL not configured")
            return
        payload = {
            "content": f"{name} CLAIMED WITH TWOHUNDRED",
            "embeds": [
                {
                    "image": {
                        "url": f"https://visage.surgeplay.com/full/{uuid}"
                    }
                }
            ]
        }

        self.connection.post(webhook, json=payload)

    @staticmethod
    def get_uuid_from_username(name: str) -> str | None:
        """Returns the UUID of a Minecraft name, or None if the name is unknown."""
        url = f"https://api.mojang.com/users/profiles/minecraft/{name}"

        try:
            response = requests.get(url, timeout=5)
            return response.json().get("id") if response.status_code == 200 else None
        except requests.RequestException:
            return None
