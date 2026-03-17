"""
Generate the OpenAPI JSON schema from the FastAPI app.

Usage:
    python scripts/generate_openapi.py

Outputs to docs/api.json.
"""

import json
import sys
from pathlib import Path

# Add project root to path so imports work.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.api.app import app


def main():
    schema = app.openapi()
    output_path = Path(__file__).resolve().parent.parent / "docs" / "api.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(schema, f, indent=2, ensure_ascii=False)

    print(f"OpenAPI schema written to {output_path}")
    print(f"  Title: {schema['info']['title']}")
    print(f"  Version: {schema['info']['version']}")
    print(f"  Paths: {len(schema['paths'])}")


if __name__ == "__main__":
    main()
