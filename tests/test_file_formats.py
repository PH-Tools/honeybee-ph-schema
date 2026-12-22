"""Each file format is checked with the Python models and with the published JSON Schema."""

import copy
import json
from collections.abc import Callable
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator
from pydantic import ValidationError

from honeybee_ph_schema.model import HbjsonModel, HbjsonModelV1, HbjsonModelV2

ROOT = Path(__file__).resolve().parents[1]
V1 = json.loads((ROOT / "tests/fixtures/v1_1_33_105.hbjson").read_text(encoding="utf-8"))
V2 = json.loads((ROOT / "tests/fixtures/v2.hbjson").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def json_schema() -> Draft202012Validator:
    schema = json.loads((ROOT / "schemas/model_json_schema.json").read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


def _ph(data: dict) -> dict:
    return data["properties"]["ph"]


def _hvac(data: dict) -> dict:
    return data["properties"]["ph_hvac"]


def _room(data: dict, extension: str) -> dict:
    return data["rooms"][0]["properties"][extension]


@pytest.mark.parametrize(("data", "model"), [(V1, HbjsonModelV1), (V2, HbjsonModelV2)])
def test_a_real_file_is_read_as_its_own_format(data, model, json_schema) -> None:
    assert type(HbjsonModel.validate_python(data)) is model
    json_schema.validate(data)


@pytest.mark.parametrize("missing", ["ph", "ph_hvac"])
def test_a_v2_file_may_have_one_extension(missing, json_schema) -> None:
    data = copy.deepcopy(V2)
    for properties in (data["properties"], *(room["properties"] for room in data["rooms"])):
        del properties[missing]
    assert type(HbjsonModel.validate_python(data)) is HbjsonModelV2
    json_schema.validate(data)


def test_a_honeybee_file_without_passive_house_data_is_accepted(json_schema) -> None:
    data = {"type": "Model", "properties": {"energy": {}}, "rooms": [{"properties": {}}]}
    HbjsonModel.validate_python(data)
    json_schema.validate(data)


def test_a_whole_number_may_be_written_as_a_decimal(json_schema) -> None:
    data = copy.deepcopy(V2)
    for extension in (_ph(data), _hvac(data)):
        extension["format_version"] = 2.0
    _room(data, "ph")["spaces"][0]["wufi_type"] = 99.0
    HbjsonModel.validate_python(data)
    json_schema.validate(data)


@pytest.mark.parametrize("data", [V1, V2])
def test_a_validated_model_can_be_validated_and_saved_again(data) -> None:
    model = HbjsonModel.validate_python(data)
    assert HbjsonModel.validate_python(model) is model
    saved = HbjsonModel.dump_python(model, exclude_unset=True, warnings="error")
    assert saved == data


def test_the_v2_model_needs_an_extension(json_schema) -> None:
    data = {"properties": {"ph": None, "ph_hvac": None}}
    with pytest.raises(ValidationError):
        HbjsonModelV2.model_validate(data)
    v2_only = json_schema.evolve(
        schema={**json_schema.schema, "oneOf": [{"$ref": "#/$defs/HbjsonModelV2"}]}
    )
    assert not v2_only.is_valid(data)


# Keys that the honeybee_ph reader looks up without a default
REQUIRED = [
    ("ph", "thermal_bridges", "psi_value"),
    ("ph", "thermal_bridges", "_group_type"),
    ("ph", "thermal_bridges", "id_num"),
    ("ph_hvac", "ventilation_systems", "supply_ducting"),
    ("ph_hvac", "hot_water_systems", "heaters"),
    ("ph_hvac", "heating_systems", "percent_coverage"),
    ("ph_hvac", "heating_systems", "user_data"),
    ("ph_hvac", "heat_pump_systems", "display_name"),
    ("ph_hvac", "heat_pump_systems", "cooling_params"),
    ("ph_hvac", "exhaust_vent_devices", "quantity"),
    ("ph_hvac", "supportive_devices", "device_type"),
    ("ph_hvac", "supportive_devices", "device_class_name"),
    ("ph_hvac", "renewable_devices", "array_size"),
]


@pytest.mark.parametrize(("extension", "category", "key"), REQUIRED)
def test_a_definition_without_a_key_the_reader_needs_is_refused(
    extension, category, key, json_schema
) -> None:
    data = copy.deepcopy(V2)
    del data["properties"][extension][category][0][key]
    with pytest.raises(ValidationError):
        HbjsonModel.validate_python(data)
    assert not json_schema.is_valid(data)


REFUSED: dict[str, tuple[dict, Callable[[dict], object]]] = {
    "later format": (V2, lambda d: [e.update(format_version=3) for e in (_ph(d), _hvac(d))]),
    "v2 without format_version": (
        V2,
        lambda d: [e.pop("format_version") for e in (_ph(d), _hvac(d))],
    ),
    "v1 marked as v2": (V1, lambda d: [e.update(format_version=2) for e in (_ph(d), _hvac(d))]),
    "one extension in each format": (V2, lambda d: d["properties"].update(ph=_ph(V1))),
    "v2 with the v1 segment key": (
        V2,
        lambda d: _ph(d).update(bldg_segments=_ph(d).pop("building_segments")),
    ),
    "v2 with the old version key": (
        V2,
        lambda d: _hvac(d).update(registry_version=_hvac(d).pop("format_version")),
    ),
    "v2 Thermal Bridges on a segment": (
        V2,
        lambda d: _ph(d)["building_segments"][0].update(
            thermal_bridges=_ph(V1)["bldg_segments"][0]["thermal_bridges"]
        ),
    ),
    "v2 HB Room with an embedded system": (
        V2,
        lambda d: _room(d, "ph_hvac").update(ventilation_system=None),
    ),
    "v2 HB Room with embedded Foundations": (
        V2,
        lambda d: _room(d, "ph").update(ph_foundations=[]),
    ),
    "v2 HB Room without a link": (V2, lambda d: _room(d, "ph_hvac").pop("hot_water_system_id")),
    "v2 HB Room without a segment": (V2, lambda d: _room(d, "ph").update(ph_bldg_segment_id=None)),
    "v2 HB Room without id_num": (V2, lambda d: _room(d, "ph_hvac").pop("id_num")),
    "PH Space without volumes": (V2, lambda d: _room(d, "ph")["spaces"][0].pop("volumes")),
    "v2 link listed twice": (
        V2,
        lambda d: _room(d, "ph_hvac").update(heating_system_ids=["id-Heater", "id-Heater"]),
    ),
    "v2 link that is not text": (
        V2,
        lambda d: _room(d, "ph_hvac").update(renewable_device_ids=[1]),
    ),
    "v2 empty Thermal Bridge collection": (
        V2,
        lambda d: _ph(d)["thermal_bridge_collections"][0].update(thermal_bridge_ids=[]),
    ),
    "v2 definition without an identifier": (
        V2,
        lambda d: _hvac(d)["ventilation_systems"][0].pop("identifier"),
    ),
    "v1 HB Room with a v2 link": (
        V1,
        lambda d: _room(d, "ph_hvac").update(ventilation_system_id="id-ERV-1"),
    ),
}


@pytest.mark.parametrize("name", REFUSED)
def test_a_file_that_mixes_or_breaks_the_formats_is_refused(name, json_schema) -> None:
    source, change = REFUSED[name]
    data = copy.deepcopy(source)
    change(data)
    with pytest.raises(ValidationError):
        HbjsonModel.validate_python(data)
    assert not json_schema.is_valid(data)


def test_every_reference_in_the_openapi_files_resolves() -> None:
    for name in ("ph-model", "ph-hvac", "ph-energy"):
        text = (ROOT / f"schemas/{name}.json").read_text(encoding="utf-8")
        schemas = json.loads(text)["components"]["schemas"]
        refs = [part.split('"')[0] for part in text.split('"$ref": "')[1:]]
        assert {ref.removeprefix("#/components/schemas/") for ref in refs} <= set(schemas), name
