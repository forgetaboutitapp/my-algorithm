#!/usr/bin/env python3
"""Append a built scheduler WebAssembly module to the deployment index."""

import base64
import hashlib
import json
import os
import sys
from pathlib import Path


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit("usage: update_deploy_index.py WASM_FILE INDEX_FILE")

    wasm_path = Path(sys.argv[1])
    index_path = Path(sys.argv[2])
    schedulers = json.loads(index_path.read_text()) if index_path.exists() else []
    if not isinstance(schedulers, list):
        raise ValueError(f"{index_path} must contain a JSON array")

    def save_wasm(data: bytes) -> str:
        filename = f"{hashlib.sha256(data).hexdigest()}.wasm"
        (index_path.parent / filename).write_bytes(data)
        return filename

    # Migrate existing entries from embedded base64 to content-addressed files.
    for scheduler in schedulers:
        if isinstance(scheduler, dict) and "data" in scheduler:
            wasm_data = base64.b64decode(scheduler.pop("data"), validate=True)
            scheduler["filename"] = save_wasm(wasm_data)

    previous_ids = [
        int(scheduler["version-id"])
        for scheduler in schedulers
        if isinstance(scheduler, dict) and "version-id" in scheduler
    ]
    is_release = os.environ["GITHUB_REF_TYPE"] == "tag"
    version = os.environ["GITHUB_REF_NAME"] if is_release else os.environ["GITHUB_SHA"]

    wasm_data = wasm_path.read_bytes()
    schedulers.append(
        {
            "version-id": max(previous_ids, default=0) + 1,
            "name": "My Algorithm",
            "description": "My Custom Algorithm",
            "version": version,
            "release": is_release,
            "license": "AGPLv3.0",
            "source-url": "https://github.com/forgetaboutitapp/my-algorithm",
            "minimal-release-version": 0,
            "filename": save_wasm(wasm_data),
            "settings-schema": "",
            "settings-default-value": "",
        }
    )

    index_path.parent.mkdir(parents=True, exist_ok=True)
    index_path.write_text(json.dumps(schedulers, indent=2) + "\n")


if __name__ == "__main__":
    main()
