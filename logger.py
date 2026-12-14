"""Colored log output for the console and for log files."""

from colorama import Fore, Style, init
from datetime import datetime
from zoneinfo import ZoneInfo
from typing import Optional
import re

# Colors are reset after each line
init(autoreset=True)

# Timezone of the log timestamps (Europe/Berlin, built-in support)
CET = ZoneInfo("Europe/Berlin")

# Log level -> color
LOG_LEVELS = {
    "DEBUG": Fore.CYAN,
    "INFO": Fore.BLUE,
    "SUCCESS": Fore.GREEN,
    "ERROR": Fore.RED,
}


def strip_ansi(text: str) -> str:
    """Removes color codes from a text, so log files stay plain text."""
    return re.sub(r'\x1B[@-_][0-?]*[ -/]*[@-~]', '', text)


def log(
    level: str,
    message: str,
    log_to_file: bool = False,
    file_path: Optional[str] = None,
    error_log_path: Optional[str] = None
) -> None:
    """Writes one line to the console and, if asked, to one or two files."""

    level = level.upper()
    now = datetime.now(CET)
    timestamp = now.strftime("%m-%d %H:%M:%S") + f"{now.microsecond // 1000:03d}"

    color = LOG_LEVELS.get(level, "")
    prefix = f"{color}[{level}]{Style.RESET_ALL}"
    formatted_message = f"{timestamp} {prefix} {message}"

    print(formatted_message)

    # Append the line to the log file of the name
    if log_to_file and file_path:
        try:
            with open(file_path, "a", encoding="utf-8") as f:
                f.write(strip_ansi(formatted_message) + "\n")
        except Exception as e:
            print(f"{timestamp} [ERROR] Failed to write to log file: {e}")

    # Append errors and successes to the extra file
    if level in ("ERROR", "SUCCESS") and error_log_path:
        try:
            with open(error_log_path, "a", encoding="utf-8") as f:
                f.write(strip_ansi(formatted_message) + "\n")
        except Exception as e:
            print(f"{timestamp} [ERROR] Failed to write to error log file: {e}")
