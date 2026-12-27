from __future__ import annotations

import json
from html.parser import HTMLParser
from pathlib import Path
from typing import Any


class _Text(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
    def handle_data(self, data: str) -> None:
        value = data.strip()
        if value:
            self.parts.append(value)
    def parse(self, value: Any) -> str | None:
        if value is None:
            return None
        if str(value) == "":
            return ""
        self.parts.clear()
        self.feed(str(value))
        self.close()
        return " ".join(self.parts) or None


def media_modality(mime_type: str | None, title: str, metadata: Any = None) -> str:
    mime = (mime_type or "").casefold()
    if mime.startswith("image/"):
        return "image"
    if mime.startswith("audio/"):
        return "audio"
    if mime.startswith("video/"):
        return "video"
    if mime == "application/ogg":
        technical = json.dumps(metadata or [], ensure_ascii=False).casefold()
        suffix = Path(title).suffix.casefold()
        if "vorbis" in technical or "audio_channels" in technical or suffix == ".oga":
            return "audio"
        if "theora" in technical or "video" in technical or suffix == ".ogv":
            return "video"
    return "other"


def duration_seconds(metadata: Any) -> float | None:
    """Read duration/length values from Commons' nested technical metadata."""
    if isinstance(metadata, dict):
        name = str(metadata.get("name", "")).casefold()
        if name in {"length", "duration", "duration_seconds"}:
            try:
                return float(metadata["value"])
            except (KeyError, TypeError, ValueError):
                pass
        for key, value in metadata.items():
            if str(key).casefold() in {"length", "duration", "duration_seconds"}:
                try:
                    return float(value)
                except (TypeError, ValueError):
                    pass
            found = duration_seconds(value)
            if found is not None:
                return found
    elif isinstance(metadata, list):
        for item in metadata:
            found = duration_seconds(item)
            if found is not None:
                return found
    return None


def plain_extmetadata(image_info: dict[str, Any]) -> dict[str, str | None]:
    parser = _Text()
    fields = ("Artist", "Credit", "ImageDescription", "Language", "InLanguage", "License", "LicenseShortName", "LicenseUrl", "UsageTerms", "AttributionRequired", "Copyrighted", "Restrictions")
    metadata = image_info.get("extmetadata", {})
    return {field: parser.parse(metadata.get(field, {}).get("value")) if isinstance(metadata.get(field), dict) else None for field in fields}
