"""An HB Model saved to HBJSON, in each Honeybee-PH file format, and the OpenAPI document."""

from __future__ import annotations

from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Discriminator, Field, Tag, TypeAdapter, model_validator

from honeybee_ph_schema._base import HbjsonObject
from honeybee_ph_schema.ph import (
    ModelPhPropertiesV1,
    ModelPhPropertiesV2,
    RoomPhPropertiesV1,
    RoomPhPropertiesV2,
)
from honeybee_ph_schema.ph_hvac import (
    ModelPhHvacPropertiesV1,
    ModelPhHvacPropertiesV2,
    RoomPhHvacPropertiesV1,
    RoomPhHvacPropertiesV2,
)


class RoomPropertiesV1(HbjsonObject):
    ph: RoomPhPropertiesV1 | None = None
    ph_hvac: RoomPhHvacPropertiesV1 | None = None


class RoomV1(HbjsonObject):
    properties: RoomPropertiesV1


class ModelPropertiesV1(HbjsonObject):
    ph: ModelPhPropertiesV1 | None = None
    ph_hvac: ModelPhHvacPropertiesV1 | None = None


class HbjsonModelV1(HbjsonObject):
    """Format 1 (Honeybee-PH 1.x): each HB Room or Building Segment embeds what it uses."""

    properties: ModelPropertiesV1
    rooms: list[RoomV1] = Field(default_factory=list)


class RoomPropertiesV2(HbjsonObject):
    ph: RoomPhPropertiesV2 | None = None
    ph_hvac: RoomPhHvacPropertiesV2 | None = None


class RoomV2(HbjsonObject):
    properties: RoomPropertiesV2


def _has_object(key: str) -> dict[str, Any]:
    return {"required": [key], "properties": {key: {"type": "object"}}}


class ModelPropertiesV2(HbjsonObject):
    """Honeybee can export a chosen set of extensions, so a file may have only one of the two."""

    # A file with neither extension has no 'format_version', so it counts as format 1.
    model_config = ConfigDict(
        json_schema_extra={"anyOf": [_has_object("ph"), _has_object("ph_hvac")]}
    )

    ph: ModelPhPropertiesV2 | None = None
    ph_hvac: ModelPhHvacPropertiesV2 | None = None

    @model_validator(mode="after")
    def _check_has_an_extension(self) -> ModelPropertiesV2:
        if self.ph is None and self.ph_hvac is None:
            raise ValueError("A format 2 file needs 'ph' or 'ph_hvac' properties.")
        return self


class HbjsonModelV2(HbjsonObject):
    """Format 2 (Honeybee-PH 2.x): the Model defines each shared object once, and HB Rooms link to it."""

    properties: ModelPropertiesV2
    rooms: list[RoomV2] = Field(default_factory=list)


def format_version_of(data: Any) -> str:
    """Return the file format of an HB Model dict: '1' if neither extension has a 'format_version'."""
    if isinstance(data, HbjsonModelV2):
        return "2"
    properties = data.get("properties") if isinstance(data, dict) else None
    for name in ("ph", "ph_hvac"):
        extension = properties.get(name) if isinstance(properties, dict) else None
        version = extension.get("format_version") if isinstance(extension, dict) else None
        if version is not None:
            return "2" if version == 2 else str(version)
    return "1"


HbjsonModel = TypeAdapter(
    Annotated[
        Annotated[HbjsonModelV1, Tag("1")] | Annotated[HbjsonModelV2, Tag("2")],
        Discriminator(format_version_of),
    ]
)


class OpenApiInfo(BaseModel):
    title: str
    version: str


class OpenApiDocument(BaseModel):
    openapi: str = Field(default="3.1.0")
    info: OpenApiInfo
    paths: dict[str, dict] = Field(default_factory=dict)
    components: dict[str, dict]
