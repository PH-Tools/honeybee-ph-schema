"""Shared pieces of the schema models."""

from __future__ import annotations

from typing import Annotated, Any, ClassVar, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    GetJsonSchemaHandler,
    model_validator,
)
from pydantic.json_schema import JsonSchemaValue
from pydantic_core import CoreSchema


class HbjsonObject(BaseModel):
    """A JSON object in an HBJSON file. Fields that are not described here are allowed.

    A subclass names in 'absent_keys' the keys that belong to the other file format, which must not
    be present. The check runs in Python and is written to the JSON Schema.
    """

    model_config = ConfigDict(extra="allow", strict=True, serialize_by_alias=True)

    absent_keys: ClassVar[tuple[str, ...]] = ()

    @model_validator(mode="before")
    @classmethod
    def _check_absent_keys(cls, data: Any) -> Any:
        found = [key for key in cls.absent_keys if isinstance(data, dict) and key in data]
        if found:
            raise ValueError(f"{found} do not belong in this file format (see 'format_version').")
        return data

    @classmethod
    def __get_pydantic_json_schema__(
        cls, core_schema: CoreSchema, handler: GetJsonSchemaHandler
    ) -> JsonSchemaValue:
        ref_or_schema = handler(core_schema)
        if cls.absent_keys:
            schema = handler.resolve_ref_schema(ref_or_schema)
            schema["not"] = {"anyOf": [{"required": [key]} for key in cls.absent_keys]}
        return ref_or_schema


def _check_unique(identifiers: list[str]) -> list[str]:
    if len(set(identifiers)) != len(identifiers):
        raise ValueError("The same identifier is listed twice.")
    return identifiers


def _whole_number(value: Any) -> Any:
    return int(value) if isinstance(value, float) and value.is_integer() else value


# JSON has one number type, so 2.0 is a valid integer in JSON Schema and in honeybee_ph.
Integer = Annotated[int, BeforeValidator(_whole_number)]
FormatVersion2 = Annotated[Literal[2], BeforeValidator(_whole_number)]

Identifier = Annotated[str, Field(min_length=1)]

# A list of links from one object to others, by identifier. A schema can check that each link is
# text and is listed once, but not that the object it names exists: honeybee_ph checks that.
IdentifierList = Annotated[
    list[Identifier], AfterValidator(_check_unique), Field(json_schema_extra={"uniqueItems": True})
]


class Definition(HbjsonObject):
    """An object with an identity of its own, which HB Rooms can share."""

    identifier: Identifier
    display_name: str | None = None
    user_data: dict[str, Any] | None = None
