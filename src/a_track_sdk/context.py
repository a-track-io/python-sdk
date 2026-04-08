from __future__ import annotations

from typing import Any, Dict, Optional


Payload = Dict[str, Any]


def merge_context(base: Optional[Payload] = None, extra: Optional[Payload] = None) -> Payload:
    base = base or {}
    extra = extra or {}

    base_user = base.get("user") or {}
    extra_user = extra.get("user") or {}

    return {
        "url": {
            **(base.get("url") or {}),
            **(extra.get("url") or {}),
        },
        "client": {
            **(base.get("client") or {}),
            **(extra.get("client") or {}),
        },
        "user": {
            **base_user,
            **extra_user,
            "attributes": {
                **(base_user.get("attributes") or {}),
                **(extra_user.get("attributes") or {}),
            },
        },
    }


def build_python_init_payload(
    *,
    url: Optional[str] = None,
    referer: Optional[str] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    locale: Optional[str] = None,
    timezone: Optional[str] = None,
    timezone_offset_minutes: Optional[int] = None,
    language: Optional[str] = None,
    platform: Optional[str] = None,
    uuid: Optional[str] = None,
    user_attributes: Optional[Dict[str, Any]] = None,
) -> Payload:
    return {
        "url": {
            "raw": url,
            "referer": referer,
        },
        "client": {
            "ipAddress": ip_address,
            "userAgent": user_agent,
            "locale": locale,
            "timezone": timezone,
            "timezoneOffsetMinutes": timezone_offset_minutes,
            "language": language,
            "platform": platform,
        },
        "user": {
            "uuid": uuid,
            "attributes": user_attributes,
        },
    }
