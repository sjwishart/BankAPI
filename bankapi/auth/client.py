"""FAPI / OAuth2 client + consent lifecycle for the BNZ Account Information API.

BNZ follows the Payments NZ API Centre standard with the FAPI security profile:
    * mutual TLS (registered client certificate)
    * signed request objects (JWT) on authorization requests
    * an account-information *consent* that the account holder authorizes, which
      then gates token issuance

This module is a STUB. The handshake details must be confirmed against the BNZ
sandbox (docs/DESIGN.md §9) before implementation. The interface below is the
contract the rest of the connector codes against.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from bankapi.config import BNZConfig


@dataclass
class TokenSet:
    access_token: str
    refresh_token: str | None
    expires_at: datetime


@dataclass
class Consent:
    consent_id: str
    expires_at: datetime


class AuthError(RuntimeError):
    pass


class ConsentExpired(AuthError):
    """Raised when the account-information consent must be re-authorized."""


class FapiAuthClient:
    """OAuth2/FAPI client with mTLS and request-object signing.

    Real implementation (M1) will use httpx (mTLS) + authlib (OAuth2/JWT).
    """

    def __init__(self, config: BNZConfig) -> None:
        self._config = config
        # TODO(M1): build an mTLS-configured httpx client from
        # config.mtls_cert / config.mtls_key and load the signing key.

    def create_consent(self) -> Consent:
        """Register an account-information consent with BNZ."""
        raise NotImplementedError("M1: implement against BNZ sandbox")

    def authorization_url(self, consent: Consent) -> str:
        """Build the signed authorization-request URL for the account holder."""
        raise NotImplementedError("M1: implement against BNZ sandbox")

    def exchange_code(self, code: str) -> TokenSet:
        """Exchange an authorization code for tokens."""
        raise NotImplementedError("M1: implement against BNZ sandbox")

    def refresh(self, tokens: TokenSet) -> TokenSet:
        """Refresh an access token; raise ConsentExpired if no longer valid."""
        raise NotImplementedError("M1: implement against BNZ sandbox")
