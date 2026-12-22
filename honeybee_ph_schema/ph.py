"""The 'ph' extension: Building Segments, Thermal Bridges, Foundations and PH Spaces."""

from __future__ import annotations

from typing import Annotated, Any, ClassVar, Literal

from pydantic import Field

from honeybee_ph_schema._base import (
    Definition,
    FormatVersion2,
    HbjsonObject,
    Identifier,
    IdentifierList,
    Integer,
)

# Files written before honeybee_ph issue #73 was fixed have the two names reversed.
ModelPhType = Literal["ModelPhProperties", "ModelPhPropertiesAbridged"]


class PhThermalBridge(Definition):
    """One Thermal Bridge run."""

    id_num: Integer | None
    display_name: str | None
    user_data: dict[str, Any] | None
    quantity: float | None
    group_type: dict[str, Any] = Field(alias="_group_type")
    psi_value: float | None = Field(description="W/mK")
    fRsi_value: float | None
    is_interior_pipe: bool | None = None
    geometry: dict[str, Any] = Field(description="A ladybug_geometry LineSegment3D or Polyline3D.")


class PhThermalBridgeCollection(HbjsonObject):
    """The Thermal Bridges assigned to one or more HB Rooms, by identifier."""

    identifier: Identifier
    thermal_bridge_ids: Annotated[IdentifierList, Field(min_length=1)]


class PhFoundation(Definition):
    """A Foundation. The other fields depend on the type."""

    foundation_type_value: str = Field(description="Such as '3-SLAB_ON_GRADE' or '5-NONE'.")


class PhBuildingSegment(Definition):
    """A Building Segment: one certification case."""

    num_floor_levels: float | None = None
    num_dwelling_units: float | None = None
    is_certified: bool | None = None
    site: dict[str, Any]
    source_energy_factors: dict[str, Any] | None = None
    co2e_factors: dict[str, Any] | None = None
    phius_certification: dict[str, Any] | None = None
    phi_certification: dict[str, Any] | None = None
    set_points: dict[str, Any] | None = None
    summer_ventilation: dict[str, Any] | None = None
    wind_exposure_type: dict[str, Any] | None = None
    mech_room_temp: float | None = Field(default=None, description="Degrees C")
    non_combustible_materials: bool | None = None


class PhBuildingSegmentV1(PhBuildingSegment):
    """A format 1 Building Segment, which stores the Thermal Bridges of all its HB Rooms."""

    thermal_bridges: dict[str, PhThermalBridge] | None = Field(
        default=None, description="Thermal Bridges by identifier."
    )


class PhBuildingSegmentV2(PhBuildingSegment):
    """A format 2 Building Segment. Its HB Rooms link to their own Thermal Bridges."""

    thermal_bridges: Annotated[dict[str, Any], Field(max_length=0)] | None = Field(
        default=None, description="Format 2 does not write this key. Only an empty one is read."
    )


class PhSpace(HbjsonObject):
    """A PH Space, stored on its HB Room in both formats."""

    identifier: Identifier | None = Field(default=None, description="Early 1.x files lack it.")
    name: str | None
    number: str | None
    quantity: float | None
    wufi_type: Integer | None
    volumes: list[dict[str, Any]]
    properties: dict[str, Any]


class ModelPhPropertiesV1(HbjsonObject):
    """An HB Model's 'ph' properties in format 1 (Honeybee-PH 1.x)."""

    absent_keys: ClassVar[tuple[str, ...]] = (
        "building_segments",
        "thermal_bridge_collections",
        "thermal_bridges",
        "foundations",
    )

    type: ModelPhType
    format_version: None = Field(default=None, description="Format 1 files do not have this key.")
    id_num: Integer | None = None
    team: dict[str, Any] | None = None
    bldg_segments: list[PhBuildingSegmentV1]


class ModelPhPropertiesV2(HbjsonObject):
    """An HB Model's 'ph' properties in format 2: each shared object is defined here, once."""

    absent_keys: ClassVar[tuple[str, ...]] = ("bldg_segments",)

    type: ModelPhType
    format_version: FormatVersion2
    id_num: Integer | None = None
    team: dict[str, Any] | None = None
    building_segments: list[PhBuildingSegmentV2]
    thermal_bridge_collections: list[PhThermalBridgeCollection]
    thermal_bridges: list[PhThermalBridge]
    foundations: list[PhFoundation]


class _RoomPhProperties(HbjsonObject):
    spaces: list[PhSpace] = Field(default_factory=list)
    specific_heat_capacity: str | None = None
    specific_heat_capacity_wh_m2k: float | None = None


class RoomPhPropertiesV1(_RoomPhProperties):
    """An HB Room's 'ph' properties in a format 1 HB Model, with its Foundations embedded."""

    absent_keys: ClassVar[tuple[str, ...]] = (
        "ph_foundation_ids",
        "thermal_bridge_collection_id",
        "thermal_bridge_collection",
    )

    type: Literal["RoomPhPropertiesAbridged", "RoomPhProperties"]
    ph_bldg_segment_id: str | None = None
    ph_foundations: list[PhFoundation] = Field(default_factory=list)


class RoomPhPropertiesV2(_RoomPhProperties):
    """An HB Room's 'ph' properties in a format 2 HB Model: links to the Model's definitions."""

    absent_keys: ClassVar[tuple[str, ...]] = (
        "ph_bldg_segment",
        "ph_foundations",
        "thermal_bridge_collection",
    )

    type: Literal["RoomPhPropertiesAbridged"]
    ph_bldg_segment_id: Identifier = Field(description="In the Model's 'building_segments'.")
    ph_foundation_ids: IdentifierList = Field(description="In the Model's 'foundations'.")
    thermal_bridge_collection_id: Identifier | None = Field(
        description="In the Model's 'thermal_bridge_collections'. Null for no Thermal Bridges."
    )
