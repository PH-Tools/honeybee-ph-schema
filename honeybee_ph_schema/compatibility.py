"""Compatibility matrix helpers for runtime/schema version tracking."""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class CompatibilityRecord:
    runtime_version: str
    format_version: int  # The HBJSON file format that this runtime writes
    schema_version: str
    status: str

    def to_dict(self) -> dict[str, str | int]:
        return asdict(self)
