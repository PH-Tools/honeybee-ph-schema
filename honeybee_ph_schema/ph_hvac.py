"""The 'ph_hvac' extension: the systems and devices that serve HB Rooms."""

from __future__ import annotations

from typing import Any, ClassVar, Literal

from pydantic import Field

from honeybee_ph_schema._base import Definition, HbjsonObject, Identifier, IdentifierList

ModelPhHvacType = Literal["ModelPhHvacProperties", "ModelPhHvacPropertiesAbridged"]


class PhVentilationSystem(Definition):
    """A Ventilation System: one ventilator and its ducts."""

    sys_type: int | None = None
    ventilation_unit: dict[str, Any] | None = None
    supply_ducting: list[dict[str, Any]] = Field(default_factory=list)
    exhaust_ducting: list[dict[str, Any]] = Field(default_factory=list)


class PhHotWaterSystem(Definition):
    """A Hot Water System. Heaters and piping are stored by identifier."""

    type: Literal["PhHvacHotWaterSystemPh", "PhHvacHotWaterSystemAbridged"]
    tank_1: dict[str, Any] | None = None
    tank_2: dict[str, Any] | None = None
    tank_buffer: dict[str, Any] | None = None
    tank_solar: dict[str, Any] | None = None
    heaters: dict[str, dict[str, Any]] = Field(default_factory=dict)
    distribution_piping: dict[str, dict[str, Any]] = Field(default_factory=dict)
    recirc_piping: dict[str, dict[str, Any]] = Field(default_factory=dict)
    number_tap_points: int | None = None
    recirc_temp: float | None = Field(default=None, description="Degrees C")
    recirc_hours: float | None = None


class PhHeatingSystem(Definition):
    """A Heating System other than a heat pump. The other fields depend on the type."""

    heating_type: str = Field(description="Such as 'PhHeatingDirectElectric'.")
    percent_coverage: float | None = Field(default=None, description="Fraction, 0 to 1.")


class PhHeatPumpSystem(Definition):
    """A Heat Pump System. The other fields depend on the type."""

    heat_pump_class_name: str = Field(description="Such as 'PhHeatPumpAnnual'.")
    percent_coverage: float | None = Field(default=None, description="Fraction, 0 to 1.")
    cooling_params: dict[str, Any] | None = None


class PhExhaustVentDevice(Definition):
    """An Exhaust Ventilator."""

    device_class_name: str = Field(description="Such as 'ExhaustVentDryer'.")
    quantity: float | None = None
    annual_runtime_minutes: float | None = None
    exhaust_flow_rate_m3s: float | None = None


class PhSupportiveDevice(Definition):
    """A Supportive Device."""

    device_class_name: str | None = None
    device_type: int | None = None
    quantity: float | None = None
    in_conditioned_space: bool | None = None
    norm_energy_demand_W: float | None = None
    annual_period_operation_khrs: float | None = None
    ihg_utilization_factor: float | None = None
    ihg_usage_profile: int | None = None


class PhRenewableDevice(Definition):
    """A Renewable Energy Device, such as a PV array."""

    device_typename: str = Field(description="Such as 'PhPhotovoltaicDevice'.")
    percent_coverage: float | None = None
    photovoltaic_renewable_energy: float | None = Field(default=None, description="kWh per year")
    array_size: float | None = Field(default=None, description="kW")
    utilization_factor: float | None = None
    location_type: int | None = None
    onsite_utilization_type: int | None = None
    offsite_utilization_type: int | None = None


_EMBEDDED_KEYS = (
    "ventilation_system",
    "hot_water_system",
    "heating_systems",
    "heat_pump_systems",
    "exhaust_vent_devices",
    "supportive_devices",
    "renewable_devices",
)
_LINK_KEYS = (
    "ventilation_system_id",
    "hot_water_system_id",
    "heating_system_ids",
    "heat_pump_system_ids",
    "exhaust_vent_device_ids",
    "supportive_device_ids",
    "renewable_device_ids",
)


class ModelPhHvacPropertiesV1(HbjsonObject):
    """An HB Model's 'ph_hvac' properties in format 1. The HB Rooms hold everything."""

    absent_keys: ClassVar[tuple[str, ...]] = (
        "ventilation_systems",
        "hot_water_systems",
        *_EMBEDDED_KEYS[2:],
    )

    type: ModelPhHvacType
    format_version: None = Field(default=None, description="Format 1 files do not have this key.")


class ModelPhHvacPropertiesV2(HbjsonObject):
    """An HB Model's 'ph_hvac' properties in format 2: each system or device is defined here, once."""

    type: ModelPhHvacType
    format_version: Literal[2]
    ventilation_systems: list[PhVentilationSystem]
    hot_water_systems: list[PhHotWaterSystem]
    heating_systems: list[PhHeatingSystem]
    heat_pump_systems: list[PhHeatPumpSystem]
    exhaust_vent_devices: list[PhExhaustVentDevice]
    supportive_devices: list[PhSupportiveDevice]
    renewable_devices: list[PhRenewableDevice]


class RoomPhHvacPropertiesV1(HbjsonObject):
    """An HB Room's 'ph_hvac' properties in a format 1 HB Model, with a full copy of each system."""

    absent_keys: ClassVar[tuple[str, ...]] = _LINK_KEYS

    type: Literal["RoomPhHvacPropertiesAbridged", "RoomPhHvacProperties"]
    id_num: int | None = None
    ventilation_system: PhVentilationSystem | None = None
    hot_water_system: PhHotWaterSystem | None = None
    heating_systems: list[PhHeatingSystem] = Field(default_factory=list)
    heat_pump_systems: list[PhHeatPumpSystem] = Field(default_factory=list)
    exhaust_vent_devices: list[PhExhaustVentDevice] = Field(default_factory=list)
    supportive_devices: list[PhSupportiveDevice] = Field(default_factory=list)
    renewable_devices: list[PhRenewableDevice] = Field(default_factory=list)


class RoomPhHvacPropertiesV2(HbjsonObject):
    """An HB Room's 'ph_hvac' properties in a format 2 HB Model: links to the Model's definitions."""

    absent_keys: ClassVar[tuple[str, ...]] = _EMBEDDED_KEYS

    type: Literal["RoomPhHvacPropertiesAbridged"]
    id_num: int | None = None
    ventilation_system_id: Identifier | None = Field(
        description="In the Model's 'ventilation_systems'. Null for none."
    )
    hot_water_system_id: Identifier | None = Field(
        description="In the Model's 'hot_water_systems'. Null for none."
    )
    heating_system_ids: IdentifierList = Field(description="In the Model's 'heating_systems'.")
    heat_pump_system_ids: IdentifierList = Field(description="In the Model's 'heat_pump_systems'.")
    exhaust_vent_device_ids: IdentifierList = Field(
        description="In the Model's 'exhaust_vent_devices'."
    )
    supportive_device_ids: IdentifierList = Field(
        description="In the Model's 'supportive_devices'."
    )
    renewable_device_ids: IdentifierList = Field(description="In the Model's 'renewable_devices'.")
