#!/usr/bin/env python3
"""Block until a relay request is pending or the pipeline has exited.

Prints ``PENDING <id> ...`` for unanswered requests (meta file present, no
response file), or ``EXITED`` when the pipeline wrote PIPELINE_EXITED.
Usage: relay_wait.py [relay_dir] [max_wait_sec]
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path


def pending(queue: Path) -> list[str]:
    ids = []
    for meta in sorted(queue.glob("*.meta.json")):
        req_id = meta.name.split(".", 1)[0]
        if not (queue / f"{req_id}.response.md").exists():
            ids.append(req_id)
    return ids


def main() -> int:
    workspace = Path(os.environ.get(
        "RESEARCHCLAW_WORKSPACE_DIR",
        str(Path(__file__).resolve().parents[2] / "local-experiments"),
    ))
    queue = Path(sys.argv[1] if len(sys.argv) > 1 else os.environ.get(
        "RESEARCHCLAW_RELAY_DIR", str(workspace / ".researchclaw" / "relay"),
    ))
    max_wait = float(sys.argv[2]) if len(sys.argv) > 2 else 3600
    start = time.monotonic()
    while time.monotonic() - start < max_wait:
        ids = pending(queue) if queue.exists() else []
        if ids:
            print("PENDING " + " ".join(ids))
            return 0
        if (queue / "PIPELINE_EXITED").exists():
            print("EXITED")
            return 0
        time.sleep(2)
    print("TIMEOUT")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
