"""Enable the traffic serving topic for Confluent Lightning Tables."""

from __future__ import annotations

import argparse
from pathlib import Path

import requests

DEFAULT_CARD = Path(__file__).resolve().parent.parent / "quickstart-streamhouse/tmp/agentic-pit-decisions-card.env"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--credential-card", type=Path, default=DEFAULT_CARD)
    args = parser.parse_args()
    values = {}
    for raw in args.credential_card.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    needed = ["F1_RTCE_API_KEY", "F1_RTCE_API_SECRET", "F1_ENVIRONMENT_ID", "F1_CLUSTER_ID", "F1_REGION"]
    missing = [key for key in needed if not values.get(key)]
    if missing:
        raise SystemExit("Credential card is missing: " + ", ".join(missing))
    response = requests.post(
        "https://api.confluent.cloud/rtce/v1/rtce-topics",
        auth=(values["F1_RTCE_API_KEY"], values["F1_RTCE_API_SECRET"]),
        json={"spec": {
            "cloud": "AWS",
            "region": values["F1_REGION"],
            "topic_name": "traffic_segment_state",
            "description": "Latest Flink-classified Bengaluru road-segment state for the Flow Bengaluru app",
            "environment": {"id": values["F1_ENVIRONMENT_ID"]},
            "kafka_cluster": {"id": values["F1_CLUSTER_ID"]},
        }},
        timeout=30,
    )
    if response.status_code in (200, 201, 202, 409):
        print("traffic_segment_state is enabled for Lightning Tables.")
        return
    raise SystemExit(f"Could not enable traffic_segment_state (HTTP {response.status_code}).")


if __name__ == "__main__":
    main()
