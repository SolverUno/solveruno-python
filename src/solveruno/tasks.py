"""Typed builders, one per captcha type.

Each builder serialises to exactly the wire object of ``POST /v1/solve``: ``type``
first, then the fields that are set, with their wire names. Unset optionals are
omitted. Enumerated values are plain strings; the server validates them.
"""

from __future__ import annotations

import base64
from dataclasses import dataclass, field, fields
from typing import Any, ClassVar, Literal, Protocol, runtime_checkable

__all__ = [
    "TaskRequest",
    "RecaptchaV2",
    "RecaptchaV3",
    "RecaptchaMobile",
    "Hcaptcha",
    "Turnstile",
    "GeetestV3",
    "GeetestV4",
    "Funcaptcha",
    "Datadome",
    "CloudflareChallenge",
    "AwsWaf",
    "Mtcaptcha",
    "Akamai",
    "Imperva",
    "Kasada",
    "ImageToText",
]


@runtime_checkable
class TaskRequest(Protocol):
    """Anything with a type slug that turns itself into the ``POST /v1/solve`` body."""

    type: ClassVar[str]

    def to_params(self) -> dict[str, Any]: ...


def _req(wire: str) -> Any:
    return field(metadata={"wire": wire})


def _opt(wire: str) -> Any:
    return field(default=None, metadata={"wire": wire})


@dataclass(frozen=True, kw_only=True)
class _Builder:
    type: ClassVar[str]

    def to_params(self) -> dict[str, Any]:
        params: dict[str, Any] = {"type": self.type}
        for f in fields(self):
            value = getattr(self, f.name)
            if value is not None:
                params[f.metadata["wire"]] = value
        return params


ApiDomain = Literal["google.com", "recaptcha.net"]


@dataclass(frozen=True, kw_only=True)
class RecaptchaV2(_Builder):
    type: ClassVar[str] = "recaptcha-v2"
    website_url: str = _req("websiteURL")
    website_key: str = _req("websiteKey")
    is_invisible: bool | None = _opt("isInvisible")
    is_enterprise: bool | None = _opt("isEnterprise")
    enterprise_payload: dict[str, Any] | None = _opt("enterprisePayload")
    data_s: str | None = _opt("dataS")
    api_domain: ApiDomain | None = _opt("apiDomain")
    cookies: str | None = _opt("cookies")
    proxy: str | None = _opt("proxy")
    user_agent: str | None = _opt("userAgent")
    callback_url: str | None = _opt("callbackUrl")


@dataclass(frozen=True, kw_only=True)
class RecaptchaV3(_Builder):
    type: ClassVar[str] = "recaptcha-v3"
    website_url: str = _req("websiteURL")
    website_key: str = _req("websiteKey")
    page_action: str = _req("pageAction")
    min_score: float | None = _opt("minScore")
    is_enterprise: bool | None = _opt("isEnterprise")
    api_domain: ApiDomain | None = _opt("apiDomain")
    cookies: str | None = _opt("cookies")
    proxy: str | None = _opt("proxy")
    user_agent: str | None = _opt("userAgent")
    callback_url: str | None = _opt("callbackUrl")


@dataclass(frozen=True, kw_only=True)
class RecaptchaMobile(_Builder):
    type: ClassVar[str] = "recaptcha-mobile"
    app_package_name: str = _req("appPackageName")
    app_key: str = _req("appKey")
    app_action: str = _req("appAction")
    app_device: Literal["android", "ios"] | None = _opt("appDevice")
    proxy: str | None = _opt("proxy")
    callback_url: str | None = _opt("callbackUrl")


@dataclass(frozen=True, kw_only=True)
class Hcaptcha(_Builder):
    type: ClassVar[str] = "hcaptcha"
    website_url: str = _req("websiteURL")
    website_key: str = _req("websiteKey")
    is_invisible: bool | None = _opt("isInvisible")
    is_enterprise: bool | None = _opt("isEnterprise")
    enterprise_payload: dict[str, Any] | None = _opt("enterprisePayload")
    proxy: str | None = _opt("proxy")
    user_agent: str | None = _opt("userAgent")
    callback_url: str | None = _opt("callbackUrl")


@dataclass(frozen=True, kw_only=True)
class Turnstile(_Builder):
    type: ClassVar[str] = "turnstile"
    website_url: str = _req("websiteURL")
    website_key: str = _req("websiteKey")
    action: str | None = _opt("action")
    data: str | None = _opt("data")
    page_data: str | None = _opt("pageData")
    proxy: str | None = _opt("proxy")
    user_agent: str | None = _opt("userAgent")
    callback_url: str | None = _opt("callbackUrl")


@dataclass(frozen=True, kw_only=True)
class GeetestV3(_Builder):
    type: ClassVar[str] = "geetest-v3"
    website_url: str = _req("websiteURL")
    gt: str = _req("gt")
    challenge: str = _req("challenge")
    geetest_api_server_subdomain: str | None = _opt("geetestApiServerSubdomain")
    proxy: str | None = _opt("proxy")
    user_agent: str | None = _opt("userAgent")
    callback_url: str | None = _opt("callbackUrl")


@dataclass(frozen=True, kw_only=True)
class GeetestV4(_Builder):
    type: ClassVar[str] = "geetest-v4"
    website_url: str = _req("websiteURL")
    captcha_id: str = _req("captchaId")
    proxy: str | None = _opt("proxy")
    user_agent: str | None = _opt("userAgent")
    callback_url: str | None = _opt("callbackUrl")


@dataclass(frozen=True, kw_only=True)
class Funcaptcha(_Builder):
    type: ClassVar[str] = "funcaptcha"
    website_url: str = _req("websiteURL")
    website_public_key: str = _req("websitePublicKey")
    funcaptcha_api_js_subdomain: str | None = _opt("funcaptchaApiJSSubdomain")
    data: str | None = _opt("data")
    proxy: str | None = _opt("proxy")
    user_agent: str | None = _opt("userAgent")
    callback_url: str | None = _opt("callbackUrl")


@dataclass(frozen=True, kw_only=True)
class Datadome(_Builder):
    type: ClassVar[str] = "datadome"
    website_url: str = _req("websiteURL")
    captcha_url: str = _req("captchaUrl")
    proxy: str = _req("proxy")
    user_agent: str = _req("userAgent")
    callback_url: str | None = _opt("callbackUrl")


@dataclass(frozen=True, kw_only=True)
class CloudflareChallenge(_Builder):
    type: ClassVar[str] = "cloudflare-challenge"
    website_url: str = _req("websiteURL")
    proxy: str = _req("proxy")
    user_agent: str = _req("userAgent")
    variant: Literal["waf", "interstitial", "uam", "js"] | None = _opt("variant")
    html: str | None = _opt("html")
    mode: Literal["cookie", "token"] | None = _opt("mode")
    website_key: str | None = _opt("websiteKey")
    page_action: str | None = _opt("pageAction")
    data: str | None = _opt("data")
    page_data: str | None = _opt("pageData")
    callback_url: str | None = _opt("callbackUrl")


@dataclass(frozen=True, kw_only=True)
class AwsWaf(_Builder):
    type: ClassVar[str] = "aws-waf"
    website_url: str = _req("websiteURL")
    website_key: str = _req("websiteKey")
    iv: str = _req("iv")
    context: str = _req("context")
    challenge_script: str | None = _opt("challengeScript")
    captcha_script: str | None = _opt("captchaScript")
    proxy: str | None = _opt("proxy")
    callback_url: str | None = _opt("callbackUrl")


@dataclass(frozen=True, kw_only=True)
class Mtcaptcha(_Builder):
    type: ClassVar[str] = "mtcaptcha"
    website_url: str = _req("websiteURL")
    website_key: str = _req("websiteKey")
    proxy: str | None = _opt("proxy")
    user_agent: str | None = _opt("userAgent")
    callback_url: str | None = _opt("callbackUrl")


@dataclass(frozen=True, kw_only=True)
class Akamai(_Builder):
    type: ClassVar[str] = "akamai"
    website_url: str = _req("websiteURL")
    proxy: str = _req("proxy")
    user_agent: str = _req("userAgent")
    script_url: str | None = _opt("scriptUrl")
    cookies: str | None = _opt("cookies")
    version: Literal["2", "3"] | None = _opt("version")
    accept_language: str | None = _opt("acceptLanguage")
    callback_url: str | None = _opt("callbackUrl")


@dataclass(frozen=True, kw_only=True)
class Imperva(_Builder):
    type: ClassVar[str] = "imperva"
    website_url: str = _req("websiteURL")
    script_url: str = _req("scriptUrl")
    cookies: str = _req("cookies")
    proxy: str = _req("proxy")
    reese84_endpoint: str | None = _opt("reese84Endpoint")
    user_agent: str | None = _opt("userAgent")
    callback_url: str | None = _opt("callbackUrl")


@dataclass(frozen=True, kw_only=True)
class Kasada(_Builder):
    type: ClassVar[str] = "kasada"
    website_url: str = _req("websiteURL")
    proxy: str = _req("proxy")
    user_agent: str = _req("userAgent")
    script_url: str | None = _opt("scriptUrl")
    callback_url: str | None = _opt("callbackUrl")


@dataclass(frozen=True, kw_only=True)
class ImageToText(_Builder):
    type: ClassVar[str] = "image-to-text"
    body: str = _req("body")
    case_sensitive: bool | None = _opt("case")
    min_length: int | None = _opt("minLength")
    max_length: int | None = _opt("maxLength")
    comment: str | None = _opt("comment")
    callback_url: str | None = _opt("callbackUrl")

    @classmethod
    def from_bytes(cls, image: bytes, **options: Any) -> ImageToText:
        """Build from raw PNG, JPEG or GIF bytes (Base64-encoded here, no ``data:`` prefix)."""
        return cls(body=base64.b64encode(image).decode("ascii"), **options)
