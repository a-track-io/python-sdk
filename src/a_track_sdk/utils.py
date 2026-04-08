from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Optional
from uuid import uuid4


Attributes = Dict[str, Any]


def create_uuid() -> str:
    return str(uuid4())


def merge_attributes(
    current: Optional[Attributes] = None,
    incoming: Optional[Attributes] = None,
    replace: bool = False,
) -> Attributes:
    current = current or {}
    incoming = incoming or {}
    return dict(incoming) if replace else {**current, **incoming}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
