# Fixtures

Both files are the same synthetic HB Model: six HB Rooms that use every kind of shared object.

| File | Written by |
|---|---|
| `v1_1_33_105.hbjson` | Released honeybee-ph 1.33.105, from PyPI |
| `v2.hbjson` | honeybee_ph branch `refactor/shared-collections-v2` at `ddc07a4` |

To write one again, run this PHX script in an environment that has only honeybee-ph installed:

```bash
python tests/test_from_HBJSON/_every_category.py <path to the .hbjson>
```
