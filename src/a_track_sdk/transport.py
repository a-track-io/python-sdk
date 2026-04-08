from __future__ import annotations

import json
from typing import Any, Callable, Dict, Optional, Protocol
from urllib import request
from urllib.error import HTTPError, URLError


class TransportProtocol(Protocol):
    def send(self, path: str, body: Dict[str, Any]) -> None:
        ...


def resolve_api_origin(geo: Optional[str] = None) -> str:
    return f"https://{geo}.api.a-track.io" if geo else "https://api.a-track.io"


class DefaultTransport:
    def __init__(self, public_key: str, geo: Optional[str] = None) -> None:
        self._public_key = public_key
        self._api_origin = resolve_api_origin(geo)

    def send(self, path: str, body: Dict[str, Any]) -> None:
        payload = json.dumps(body).encode("utf-8")
        req = request.Request(
            url=f"{self._api_origin}{path}",
            data=payload,
            headers={
                "content-type": "application/json",
                "x-a-track-key": self._public_key,
            },
            method="POST",
        )

        try:
            with request.urlopen(req) as response:
                status = getattr(response, "status", 200)
                if status < 200 or status >= 300:
                    raise RuntimeError(f"ATrack Python SDK request failed: {status}")
        except HTTPError as exc:
            raise RuntimeError(f"ATrack Python SDK request failed: {exc.code} {exc.reason}") from exc
        except URLError as exc:
            raise RuntimeError(f"ATrack Python SDK request failed: {exc.reason}") from exc
