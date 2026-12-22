"""Generate OpenAPI and JSON Schema artifacts."""

from __future__ import annotations

import json
from pathlib import Path

import yaml
from pydantic import BaseModel
from pydantic.json_schema import models_json_schema

from honeybee_ph_schema.compatibility import CompatibilityRecord
from honeybee_ph_schema.model import HbjsonModel, OpenApiDocument, OpenApiInfo
from honeybee_ph_schema.ph_energy import PhEnergyProperties
from honeybee_ph_schema.ph_hvac import (
    ModelPhHvacPropertiesV1,
    ModelPhHvacPropertiesV2,
    RoomPhHvacPropertiesV1,
    RoomPhHvacPropertiesV2,
)

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = ROOT / "schemas"
OPENAPI_REFS = "#/components/schemas/{model}"


def _write_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _write_yaml(path: Path, data: dict) -> None:
    path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")


def _build_openapi(title: str, schemas: dict[str, dict], version: str) -> dict:
    doc = OpenApiDocument(
        info=OpenApiInfo(title=title, version=version), components={"schemas": schemas}
    )
    return doc.model_dump(exclude_none=True)


def _component_schemas(*models: type[BaseModel]) -> dict[str, dict]:
    """Return the schemas of these models, and of every model they refer to, by name."""
    _, schema = models_json_schema(
        [(model, "validation") for model in models], ref_template=OPENAPI_REFS
    )
    return schema["$defs"]


def _hbjson_model_schemas() -> dict[str, dict]:
    root = HbjsonModel.json_schema(ref_template=OPENAPI_REFS)
    return {**root.pop("$defs"), "HbjsonModel": root}


def build_all(version: str = "0.1.0") -> None:
    SCHEMAS.mkdir(parents=True, exist_ok=True)

    model_schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "HbjsonModel",
        **HbjsonModel.json_schema(),
    }
    hvac_schemas = _component_schemas(
        ModelPhHvacPropertiesV1,
        ModelPhHvacPropertiesV2,
        RoomPhHvacPropertiesV1,
        RoomPhHvacPropertiesV2,
    )

    model_openapi = _build_openapi("HbjsonModel", _hbjson_model_schemas(), version)
    hvac_openapi = _build_openapi("PhHvacProperties", hvac_schemas, version)
    energy_openapi = _build_openapi(
        "PhEnergyProperties", _component_schemas(PhEnergyProperties), version
    )

    _write_json(SCHEMAS / "model_json_schema.json", model_schema)
    _write_json(SCHEMAS / "ph-model.json", model_openapi)
    _write_yaml(SCHEMAS / "ph-model.yaml", model_openapi)
    _write_json(SCHEMAS / "ph-hvac.json", hvac_openapi)
    _write_yaml(SCHEMAS / "ph-hvac.yaml", hvac_openapi)
    _write_json(SCHEMAS / "ph-energy.json", energy_openapi)
    _write_yaml(SCHEMAS / "ph-energy.yaml", energy_openapi)

    compatibility = {
        "records": [
            CompatibilityRecord(
                runtime_version=runtime_version,
                format_version=format_version,
                schema_version=version,
                status="exact-match",
            ).to_dict()
            for runtime_version, format_version in (("1.x", 1), ("2.x", 2))
        ]
    }
    _write_json(SCHEMAS / "compatibility-matrix.json", compatibility)
