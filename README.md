# honeybee-ph-schema

Schema contracts for Honeybee-PH HBJSON extensions.

This repository is intentionally separate from `honeybee_ph` runtime code. It publishes machine-readable schema artifacts (OpenAPI and JSON Schema) that downstream consumers can use for code generation and contract testing.

## Goals

- Mirror runtime serialization behavior from `honeybee_ph` without changing runtime APIs.
- Publish versioned schema artifacts for PH core, PH-HVAC, and PH-Energy extension payloads.
- Detect schema drift in CI and classify compatibility impact.

## Quick Start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
python scripts/build_schemas.py
pytest
```

## File formats

An HB Model written by Honeybee-PH 2.x has `format_version: 2` in its `ph` and `ph_hvac`
properties. A file from 1.x has no `format_version` and counts as format 1. `HbjsonModel` reads that
key and checks the file against `HbjsonModelV1` or `HbjsonModelV2`.

| | Format 1 | Format 2 |
|---|---|---|
| Building Segments | Model `ph.bldg_segments` | Model `ph.building_segments` |
| Thermal Bridges | On each Building Segment | Model `ph.thermal_bridges`, grouped in `ph.thermal_bridge_collections` |
| Foundations | A copy on each HB Room | Model `ph.foundations` |
| HVAC, hot water, PV and other devices | A copy on each HB Room | Model `ph_hvac`, one list per kind |
| HB Rooms | Hold what they use | Link to the Model's lists by identifier |

```python
import json
from honeybee_ph_schema.model import HbjsonModel

HbjsonModel.validate_python(json.load(open("model.hbjson")))
```

What the schema does not check or describe:

- **Links between objects.** A link to an identifier that the Model does not define passes here.
  `honeybee_ph` refuses it when it loads the file.
- **Agreement between the Model and its HB Rooms.** An HB Room without the `ph` properties that its
  Model has, or with links to an extension that the Model lacks, also passes here and is refused there.
- **Details of each object.** Fields that are not described are allowed. Ducts, piping, climate and
  certification settings are plain objects.
- **HB Rooms saved on their own.** They have no `format_version` and embed full objects in both formats.
- **The `energy` extension.** `ph_energy.py` is still a placeholder.

## Artifacts

`schemas/model_json_schema.json` is the JSON Schema of a whole HBJSON file (`HbjsonModel`). The
`ph-*.json` and `ph-*.yaml` files have the same definitions as OpenAPI components.


Generated files are committed under `schemas/`:

- `schemas/ph-model.json`
- `schemas/ph-model.yaml`
- `schemas/ph-hvac.json`
- `schemas/ph-hvac.yaml`
- `schemas/ph-energy.json`
- `schemas/ph-energy.yaml`
- `schemas/model_json_schema.json`
- `schemas/compatibility-matrix.json`

## CI and Release

- `ci.yml` validates tests and fails if generated artifacts are stale.
- `release.yml` builds artifacts on tags and attaches schema files to GitHub Releases.
- `sync-from-runtime.yml` listens for `repository_dispatch` events from `honeybee_ph` releases and opens update PRs.
