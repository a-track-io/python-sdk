from __future__ import annotations

import json
from typing import Any, Dict, Optional

from .context import merge_context
from .storage import MemoryStorage, StorageProtocol
from .transport import DefaultTransport, TransportProtocol
from .utils import create_uuid, merge_attributes, now_iso
from .version import SDK_VERSION


Payload = Dict[str, Any]


class ATrackSdk:
    def __init__(
        self,
        *,
        public_key: str,
        geo: Optional[str] = None,
        init_endpoint: str = "/init",
        attributes_endpoint: str = "/attributes",
        event_endpoint: str = "/event",
        storage_key: Optional[str] = None,
        storage: Optional[StorageProtocol] = None,
        transport: Optional[TransportProtocol] = None,
        init: Optional[Payload] = None,
    ) -> None:
        self._public_key = public_key
        self._storage = storage or MemoryStorage()
        self._transport = transport or DefaultTransport(public_key=public_key, geo=geo)
        self._storage_key = storage_key or f"a-track:{public_key}"
        self._init_endpoint = init_endpoint
        self._attributes_endpoint = attributes_endpoint
        self._event_endpoint = event_endpoint
        self._default_init = init or {}
        self._state: Optional[Payload] = None

    def init(self, payload: Optional[Payload] = None) -> Payload:
        self._load_state()
        payload = payload or {}
        user = payload.get("user") or {}

        return self._upsert_init(
            uuid=user.get("uuid"),
            attributes=user.get("attributes"),
            context=merge_context(self._default_init, payload),
            mode="merge",
        )

    def set_attributes(self, attributes: Optional[Dict[str, Any]] = None, *, replace: bool = False) -> Payload:
        self._load_state()
        attributes = attributes or {}

        uuid = self.get_uuid() or create_uuid()
        if not self._state or self._state.get("uuid") != uuid:
            self._upsert_init(uuid=uuid)

        profile = self._state["profile"] if self._state else {}
        timestamp = now_iso()
        next_attributes = merge_attributes(profile.get("attributes"), attributes, replace=replace)
        next_profile = {
            "uuid": uuid,
            "attributes": next_attributes,
            "createdAt": profile.get("createdAt") or timestamp,
            "updatedAt": timestamp,
        }

        self._transport.send(
            self._attributes_endpoint,
            {
                "sdkVersion": SDK_VERSION,
                "uuid": uuid,
                "mode": "replace" if replace else "merge",
                "attributes": attributes,
                "profile": next_profile,
            },
        )

        self._state = {
            "uuid": uuid,
            "profile": next_profile,
            "context": (self._state or {}).get("context") or self._default_init,
        }
        self._persist_state()
        return next_profile

    def track(self, payload: Payload) -> None:
        self._load_state()
        event = payload.get("event")
        if not event:
            raise ValueError("ATrack Python SDK requires event name.")

        uuid = payload.get("uuid") or self.get_uuid() or create_uuid()
        if not self._state or self._state.get("uuid") != uuid:
            self._upsert_init(uuid=uuid)

        context = merge_context((self._state or {}).get("context"), payload.get("context") or {})
        self._transport.send(
            self._event_endpoint,
            {
                "sdkVersion": SDK_VERSION,
                "uuid": uuid,
                "event": event,
                "attributes": payload.get("attributes") or {},
                "timestamp": payload.get("timestamp") or now_iso(),
                "context": context,
            },
        )

    def reset(self) -> None:
        self._state = None
        self._storage.remove(self._storage_key)

    def get_uuid(self) -> Optional[str]:
        return self._state.get("uuid") if self._state else None

    def get_user(self) -> Optional[Payload]:
        return self._state.get("profile") if self._state else None

    def get_profile(self) -> Optional[Payload]:
        return self._state.get("profile") if self._state else None

    def _upsert_init(
        self,
        *,
        uuid: Optional[str] = None,
        attributes: Optional[Dict[str, Any]] = None,
        context: Optional[Payload] = None,
        mode: str = "merge",
    ) -> Payload:
        self._load_state()

        previous = self._state or {}
        previous_profile = previous.get("profile") or {}
        resolved_uuid = uuid or previous.get("uuid") or create_uuid()
        next_context = merge_context(previous.get("context"), context or self._default_init)
        next_attributes = merge_attributes(previous_profile.get("attributes"), attributes, replace=(mode == "replace"))
        timestamp = now_iso()

        profile = {
            "uuid": resolved_uuid,
            "attributes": next_attributes,
            "createdAt": previous_profile.get("createdAt") or timestamp,
            "updatedAt": timestamp,
        }

        self._transport.send(
            self._init_endpoint,
            {
                "sdkVersion": SDK_VERSION,
                "uuid": resolved_uuid,
                "isNewUser": not previous or previous.get("uuid") != resolved_uuid,
                "mode": mode,
                "context": next_context,
                "attributes": next_attributes,
                "profile": profile,
            },
        )

        result = {
            "uuid": resolved_uuid,
            "isNewUser": not previous or previous.get("uuid") != resolved_uuid,
            "profile": profile,
        }

        self._state = {
            "uuid": resolved_uuid,
            "profile": profile,
            "context": next_context,
        }
        self._persist_state()
        return result

    def _load_state(self) -> None:
        if self._state is not None:
            return

        raw = self._storage.get(self._storage_key)
        if not raw:
            return

        try:
            self._state = json.loads(raw)
        except json.JSONDecodeError:
            self._storage.remove(self._storage_key)

    def _persist_state(self) -> None:
        if self._state is None:
            return

        self._storage.set(self._storage_key, json.dumps(self._state))


def create_a_track_sdk(**kwargs: Any) -> ATrackSdk:
    return ATrackSdk(**kwargs)
