# Twohundred

Twohundred is a Minecraft name claimer. It checks if a name is free and claims
it with your own accounts. Version 6.1 of the claimer works without proxies.

## What is in this project

| Folder | Content |
| --- | --- |
| `v6.1/` | The claimer, version 6.1. No proxies. |
| `droptime/` | Tool that measures the time a name needs to become free. |
| `tests/` | Test scripts, notes and the old release `v6.0.zip`. |
| `releases.txt` | Change log of all versions. |
| `todo.txt` | Open bugs and notes. |

## How the claimer works

1. The tool logs in to every account in `accounts/`.
2. Check accounts ask the Minecraft API if the name is free.
3. When a name is free, claim accounts send the name change request.
4. The tool changes the skin of the winning account and sends a Discord message.

The tool stops after the first successful claim.

## What is new in version 6.1

- No proxies. All requests go from your own IP address.
- All parts are called claimer now: the module file, the class and the menu name.
- No creator names and no personal data in the code.
- `config/proxies.txt` and the proxy code are removed.
- `config.json` has no `proxyless` switch any more, because the tool is always proxyless.
- Requests also ignore proxy settings from Windows environment variables.
- You can use the tool without a proxy list.

## Requirements

- Windows, Linux or macOS
- Python 3.10 or newer (`match` is used, and `zoneinfo`)
- `pip install -r v6.1/requirements.txt`

## Setup

1. Install the packages:

   ```
   pip install -r v6.1/requirements.txt
   ```

2. Copy the account examples and put your own accounts in them:

   ```
   cd v6.1
   cp accounts/check_accounts.example.txt accounts/check_accounts.txt
   cp accounts/claim_accounts.example.txt accounts/claim_accounts.txt
   ```

   Each line has the form `email:password`. The tool splits the line at the
   first `:`.

3. Open `config/config.json` and set your values:

   ```json
   {
     "skin_url": "https://i.imgur.com/test.png",
     "skin_variant": "slim",
     "discord_webhook_url": "https://discord.com/api/webhooks/..."
   }
   ```

   - `skin_url`: skin that the winning account gets.
   - `skin_variant`: `slim` or `classic`.
   - `discord_webhook_url`: webhook for the success message. Leave it empty to turn the message off.

## Run

```
cd v6.1
python main.py
```

The tool asks for the claimer type and the name. Then it logs in to all accounts.
This takes about 30 seconds per account, so a run with 4 accounts needs about
2 minutes before the check starts.

## Logs

- `logs/<name>.txt` keeps every claim attempt and the result.
- The console shows the live log.

## Account types

The tool reads the account type at login:

- `CLAIMED`: the account already has a Minecraft name. The tool sends 3 name
  change requests per claim.
- `UNCLAIMED`: the account has no name yet. The tool sends 2 name change
  requests per claim.

## Speed and rate limits

Version 6.1 sends all requests from one IP address. Minecraft limits requests
per IP, so more accounts do not always make the tool faster.

- The check loop makes about `check accounts / 16` requests per second in total.
  Four check accounts make about 15 checks per minute.
- A `429` answer means the IP is rate limited. The log shows `Ratelimited`.
  Reduce the number of check accounts and try again later.
- The check loop waits `16 / number of check accounts` seconds between checks.

## Proxies

Version 6.1 does not support proxies. Use version 6.0 (`tests/v6.0.zip`) if you
want proxies.

## Troubleshooting

| Message | Meaning |
| --- | --- |
| `Invalid credentials.` | The email or password in the account file is wrong. |
| `2FA is enabled but not supported yet!` | Turn off two-factor login for this account. |
| `This account doesn't have an Xbox account` | The Microsoft account never made an Xbox profile. |
| `No claiming accounts yet.` | `accounts/claim_accounts.txt` is empty. |
| `Not enough checking accounts yet.` | `accounts/check_accounts.txt` is empty. |
| `Bearer token expired.` | The tool logs in again on its own. |

## Notes

- Keep `accounts/` and `config/config.json` private. They hold passwords and a
  webhook link.
- Use only accounts that you own.
- Automation of name changes can break the Minecraft terms of use.
