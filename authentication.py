"""Microsoft and Xbox Live login.

The password goes to the Microsoft login page. The answer of this page becomes
a Minecraft bearer token.
"""

from typing import NamedTuple

import json

from datetime import datetime, timedelta, timezone

import requests
from requests import Response
from requests import Session

from bs4 import BeautifulSoup
import re

from account_models import AccountDetails, AccountType, RawAccount

from logger import log

AUTHORIZE = "https://login.live.com/oauth20_authorize.srf?client_id=000000004C12AE6F&redirect_uri=https://login.live.com/oauth20_desktop.srf&scope=service::user.auth.xboxlive.com::MBI_SSL&display=touch&response_type=token&locale=en"
XBL = "https://user.auth.xboxlive.com/user/authenticate"
XSTS = "https://xsts.auth.xboxlive.com/xsts/authorize"

userAgent = "Mozilla/5.0 (XboxReplay; XboxLiveAuth/3.0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/71.0.3578.98 Safari/537.36"

login_with_xbox = "https://api.minecraftservices.com/authentication/login_with_xbox"
ownership = "https://api.minecraftservices.com/entitlements/mcstore"
profile = "https://api.minecraftservices.com/minecraft/profile"


class PreAuthResponse(NamedTuple):
    """Data from the login page that the login form needs."""

    response: Response
    url_post: str
    ppft: str


class UserLoginResponse(NamedTuple):
    """Tokens that the Microsoft login returns."""

    refresh_token: str
    access_token: str
    expires_in: int
    loggedin: bool = False


class XBLAuthenticateResponse(NamedTuple):
    """Xbox Live token and user hash."""

    user_hash: str
    token: str


class XSTSAuthenticateResponse(NamedTuple):
    """XSTS token and user hash."""

    user_hash: str
    token: str


class Microsoft:
    """The three Microsoft and Xbox steps of the login."""

    def __init__(self, client: Session = None) -> None:
        """Takes a session for all requests, or makes a new one."""
        self.client = client if client is not None else Session()

    def xbl_authenticate(self, login_resp: UserLoginResponse) -> XBLAuthenticateResponse:
        """Changes the Microsoft token into an Xbox Live token."""
        headers = {
            "User-Agent": userAgent,
            "Accept": "application/json",
            "x-xbl-contract-version": "0"
        }

        payload = {
            "RelyingParty": "http://auth.xboxlive.com",
            "TokenType": "JWT",
            "Properties": {
                "AuthMethod": "RPS",
                "SiteName": "user.auth.xboxlive.com",
                "RpsTicket": login_resp.access_token,
            }
        }

        resp = self.client.post(XBL, json=payload, headers=headers)

        if resp.status_code != 200:
            raise Exception("XBL Authentication failed")

        data = resp.json()

        return XBLAuthenticateResponse(
            token=data["Token"],
            user_hash=data["DisplayClaims"]["xui"][0]["uhs"]
        )

    def xsts_authenticate(self, xbl_resp: XBLAuthenticateResponse) -> XSTSAuthenticateResponse:
        """Gets an XSTS token for the Minecraft service."""
        headers = {
            "User-Agent": userAgent,
            "Accept": "application/json",
            "x-xbl-contract-version": "1"
        }

        payload = {
            "RelyingParty": "rp://api.minecraftservices.com/",
            "TokenType": "JWT",
            "Properties": {
                "SandboxId": "RETAIL",
                "UserTokens": [
                    xbl_resp.token
                ]
            }
        }

        resp = self.client.post(XSTS, json=payload, headers=headers)

        if resp.status_code != 200:
            if resp.status_code == 401:
                json = resp.json()
                if json["XErr"] == "2148916233":
                    raise Exception("This account doesn't have an Xbox account")
                elif json["XErr"] == "2148916238":
                    raise Exception("The account is a child (under 18)")
                else:
                    raise Exception(f"Unknown XSTS error code: {json['XErr']}")
            else:
                raise Exception("XSTS Authentication failed")

        data = resp.json()

        return XSTSAuthenticateResponse(
            token=data["Token"],
            user_hash=data["DisplayClaims"]["xui"][0]["uhs"]
        )

    def login_with_xbox(self, token: str, user_hash: str) -> str:
        """Returns the Minecraft bearer token of the account."""
        headers = {
            "Accept": "application/json",
            "User-Agent": userAgent
        }

        payload = {"identityToken": f"XBL3.0 x={user_hash};{token}"}

        resp = self.client.post(login_with_xbox, json=payload, headers=headers)

        if "access_token" not in resp.text:
            raise Exception("LoginWithXbox Authentication failed")

        return resp.json()["access_token"]

    def user_hash_game(self, access_token: str) -> bool:
        """Returns True if the account owns Minecraft."""
        headers = {
            "Accept": "application/json",
            "User-Agent": userAgent,
            "Authorization": f"Bearer {access_token}"
        }

        resp = self.client.get(ownership, headers=headers)

        return len(resp.json()["items"]) > 0

    def has_profile(self, access_token: str) -> bool:
        """Returns True if the account already has a Minecraft name."""
        headers = {
            "Accept": "application/json",
            "User-Agent": userAgent,
            "Authorization": f"Bearer {access_token}"
        }

        resp = self.client.get(profile, headers=headers)
        return resp.status_code == 200


class XboxLive:
    """The Microsoft login page and its login form."""

    def __init__(self, client: requests.Session = None) -> None:
        """Takes a session for all requests, or makes a new one."""
        self.client = client if client is not None else requests.Session()

    def pre_auth(self) -> PreAuthResponse:
        """Reads the login page and returns the fields of its login form."""
        resp = self.client.get(AUTHORIZE, headers={"User-Agent": userAgent}, allow_redirects=True)

        config = self.get_credentials(resp.text)
        url_post = config.get('urlPost')
        sfttag_raw = config.get('sFTTag')

        sfttag_html = sfttag_raw.encode().decode('unicode_escape')
        soup = BeautifulSoup(sfttag_html, "html.parser")
        ppft = soup.find("input", {"name": "PPFT"})["value"]

        if url_post is None or ppft is None:
            raise Exception("Failed to extract PPFT or urlPost")

        return PreAuthResponse(
            response=resp,
            ppft=ppft,
            url_post=url_post
        )
    
    def get_credentials(self, text):
        """Finds the JSON data block in the HTML of the login page."""
        config_match = re.search(r'var\s+ServerData\s*=\s*(\{.*?\});', text, re.DOTALL)
        config_data = json.loads(config_match.group(1))
        return config_data

    def user_login(self, email: str, password: str, preauth: PreAuthResponse) -> UserLoginResponse:
        """Posts the login form and returns the tokens from the redirect URL."""
        postData = f"login={self.encode(email)}&loginfmt={self.encode(email)}&passwd={self.encode(password)}&PPFT={preauth.ppft}"
        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": userAgent
        }

        resp = self.client.post(url=preauth.url_post, data=postData, cookies=preauth.response.cookies, headers=headers,
                                allow_redirects=True)
        if "access_token" not in resp.url and resp.url == preauth.url_post:
            if "Sign in to" in resp.text:
                raise Exception("Invalid credentials.")
            elif "Help us protect your account" in resp.text:
                raise Exception("2FA is enabled but not supported yet!")
            else:
                raise Exception(f"Something went wrong. Status Code: {resp.status_code}")

        data = resp.url.split("#")[1].split("&")

        return UserLoginResponse(
            refresh_token=data[4].split("=")[1],
            access_token=data[0].split("=")[1],
            expires_in=int(data[2].split("=")[1]),
            loggedin=True
        )

    def encode(self, data: str) -> str:
        """Makes a text safe for use in a URL."""
        return requests.utils.quote(data)

class Authentication:
    """Runs the full login for one account."""

    @staticmethod
    def auth(raw_account: RawAccount) -> AccountDetails:
        """Logs in and returns the account details with the bearer token."""
        log("INFO", f"Starting authentication for {raw_account.email}.")
        email = raw_account.email
        password = raw_account.password

        client = Session()
        # Send authentication requests directly, never through a proxy from the environment
        client.trust_env = False

        xbx = XboxLive(client)
        mic = Microsoft(client)

        login = xbx.user_login(email, password, xbx.pre_auth())
        xbl = mic.xbl_authenticate(login)
        xsts = mic.xsts_authenticate(xbl)

        access_token = mic.login_with_xbox(xsts.token, xsts.user_hash)
        has_game = mic.user_hash_game(access_token)

        if has_game:
            has_profile = mic.has_profile(access_token)
            account_type = AccountType.CLAIMED if has_profile else AccountType.UNCLAIMED

            access_token_expiration = datetime.now(timezone.utc) + timedelta(hours=23)

            account_details = AccountDetails(
                email=email,
                password=password,
                access_token=access_token,
                access_token_expiration=access_token_expiration,
                account_is_active=True,
                account_type=account_type,
            )

            log("INFO", f"Authentication successful for {account_details.email}.")
            return account_details

        else:
            return AccountDetails(None, None, None, None, None, None)

    @staticmethod
    def reauth(account: AccountDetails) -> AccountDetails:
        """Logs in again and replaces the old bearer token."""

        log("INFO", f"Reauthenticating {account.email}")

        new_account = Authentication.auth(
            RawAccount(
                email=account.email,
                password=account.password,
            )
        )

        account.access_token = new_account.access_token
        if new_account.access_token is None:
            log("ERROR", f"Reauthentication failed for {account.email}")
            raise Exception(f"Reauthentication failed for {account.email}")
        account.access_token_expiration = new_account.access_token_expiration
        account.account_is_active = new_account.account_is_active

        return account
