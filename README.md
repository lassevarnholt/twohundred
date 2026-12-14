# Twohundred

Twohundred is a Minecraft name claimer. It checks if a name is free and claims
it with your own accounts. It works without proxies.

## How it works

1. The tool logs in to every account in the account files.
2. Check accounts ask the Minecraft API if the name is free.
3. When a name is free, claim accounts send the name change request.
4. The tool changes the skin of the winning account and sends a Discord message.

The tool stops after the first successful claim.

## Requirements

- Windows, Linux or macOS
- Python 3.10 or newer (`match` is used, and `zoneinfo`)
- `requests`, `beautifulsoup4` and `colorama`

## Setup

1. Install the packages in the folder of the tool:

   ```
   pip install -r requirements.txt
   ```

   Or install them one by one:

   ```
   pip install requests beautifulsoup4 colorama
   ```

2. Make the folder `accounts/` and add two files. Each line has the form
   `email:password`. The tool splits the line at the first `:`.

   `accounts/check_accounts.txt` holds the accounts that only check the name:

   ```
   your.check.account1@example.com:YourPassword1
   your.check.account2@example.com:YourPassword2
   ```

   `accounts/claim_accounts.txt` holds the accounts that claim the name:

   ```
   your.claim.account@example.com:YourPassword1
   ```

3. Make the folder `config/` and add the file `config/config.json`:

   ```json
   {
     "skin_url": "https://i.imgur.com/6YakwFC.png",
     "skin_variant": "slim",
     "discord_webhook_url": "https://discord.com/api/webhooks/..."
   }
   ```

   - `skin_url`: skin that the winning account gets.
   - `skin_variant`: `slim` or `classic`.
   - `discord_webhook_url`: webhook for the success message. Leave it empty to
     turn the message off.

## Run

```
python main.py
```

The tool asks for the claimer type and the name. Then it logs in to all
accounts. This takes about 30 seconds per account, so a run with 4 accounts
needs about 2 minutes before the check starts.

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

The tool sends all requests from one IP address. Minecraft limits requests per
IP, so more accounts do not always make the tool faster.

- The check loop makes about `check accounts / 16` requests per second in total.
  Four check accounts make about 15 checks per minute.
- A `429` answer means the IP is rate limited. The log shows `Ratelimited`.
  Reduce the number of check accounts and try again later.
- The check loop waits `16 / number of check accounts` seconds between checks.

## Proxies

The tool does not support proxies. All requests go from your own IP address.
Proxy settings in your environment are ignored.

## Troubleshooting

| Message | Meaning |
| --- | --- |
| `Invalid credentials.` | The email or password in the account file is wrong. |
| `2FA is enabled but not supported yet!` | Turn off two-factor login for this account. |
| `This account doesn't have an Xbox account` | The Microsoft account never made an Xbox profile. |
| `No claiming accounts yet.` | The file `accounts/claim_accounts.txt` is empty. |
| `Not enough checking accounts yet.` | The file `accounts/check_accounts.txt` is empty. |
| `Bearer token expired.` | The tool logs in again on its own. |

## Notes

- Keep `accounts/` and `config/config.json` private. They hold passwords and a
  webhook link.
- Use only accounts that you own.
- Automation of name changes can break the Minecraft terms of use.
