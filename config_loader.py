"""Reads the settings from config/config.json."""

import json

# Path of the settings file, relative to the folder of main.py
config_path = "config/config.json"


class Config:
    """Gives the settings to all parts of the tool."""

    @staticmethod
    def load_config() -> dict:
        """Reads the whole settings file and returns it as a dict."""
        with open(config_path, "r", encoding="utf-8") as config:
            return json.load(config)

    @staticmethod
    def get_skin_variant() -> str:
        """Returns the skin type, 'slim' or 'classic'."""
        config = Config.load_config()
        return config.get("skin_variant")

    @staticmethod
    def get_skin_url() -> str:
        """Returns the link of the skin picture."""
        config = Config.load_config()
        return config.get("skin_url")

    @staticmethod
    def get_discord_webhook_url() -> str:
        """Returns the Discord webhook link, or an empty value if it is not set."""
        config = Config.load_config()
        return config.get("discord_webhook_url")
