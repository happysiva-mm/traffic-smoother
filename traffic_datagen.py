"""Publish deterministic synthetic road observations to the Confluent source topic."""

from __future__ import annotations

import argparse
import os
import random
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from confluent_kafka import Producer
from confluent_kafka.schema_registry import SchemaRegistryClient
from confluent_kafka.schema_registry.avro import AvroSerializer
from confluent_kafka.serialization import MessageField, SerializationContext

from traffic_app import state

DEFAULT_CARD = Path(__file__).resolve().parent.parent / "quickstart-streamhouse/tmp/agentic-pit-decisions-card.env"
TOPIC = "traffic_speed_observations"


def load_card(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def required(values: dict[str, str], field: str, env_name: str) -> str:
    value = os.environ.get(env_name) or values.get(field)
    if not value:
        raise SystemExit(f"Missing {field}. Pass a valid F1 credential card or set {env_name}.")
    return value


def utc_datetime(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--credential-card", type=Path, default=DEFAULT_CARD)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--start-time", default="2026-12-03T08:00:00Z")
    parser.add_argument("--interval-seconds", type=float, default=5)
    parser.add_argument("--once", action="store_true", help="Publish one snapshot and exit.")
    args = parser.parse_args()

    values = load_card(args.credential_card)
    bootstrap = required(values, "F1_KAFKA_BOOTSTRAP", "TRAFFIC_KAFKA_BOOTSTRAP").split("://", 1)[-1]
    kafka_key = required(values, "F1_KAFKA_API_KEY", "TRAFFIC_KAFKA_API_KEY")
    kafka_secret = required(values, "F1_KAFKA_API_SECRET", "TRAFFIC_KAFKA_API_SECRET")
    sr_url = required(values, "F1_SCHEMA_REGISTRY_URL", "TRAFFIC_SCHEMA_REGISTRY_URL")
    sr_key = required(values, "F1_SR_API_KEY", "TRAFFIC_SCHEMA_REGISTRY_API_KEY")
    sr_secret = required(values, "F1_SR_API_SECRET", "TRAFFIC_SCHEMA_REGISTRY_API_SECRET")

    producer = Producer({
        "bootstrap.servers": bootstrap,
        "security.protocol": "SASL_SSL",
        "sasl.mechanisms": "PLAIN",
        "sasl.username": kafka_key,
        "sasl.password": kafka_secret,
    })
    registry = SchemaRegistryClient({
        "url": sr_url,
        "basic.auth.user.info": f"{sr_key}:{sr_secret}",
    })
    serializer = AvroSerializer(
        registry,
        schema_str=None,
        conf={"auto.register.schemas": False, "use.latest.version": True},
    )
    start = utc_datetime(args.start_time)
    tick = 0
    random.seed(args.seed)

    print(f"Publishing synthetic observations to {TOPIC}. Ctrl-C stops the stream.")
    try:
        while True:
            snapshot = state(args.seed, tick, start)
            event_ms = int((start + timedelta(minutes=5 * tick)).timestamp() * 1000)
            for road in snapshot["roads"]:
                value = {
                    "segment_id": road["id"],
                    "segment_name": road["name"],
                    "corridor": road["corridor"],
                    "map_x": road["x"],
                    "map_y": road["y"],
                    "speed_kmph": road["speed"],
                    "flow_vehicles_hour": road["flow"],
                    "queue_m": road["queue"],
                    "event_time_ms": event_ms,
                }
                producer.produce(
                    TOPIC,
                    key=road["id"].encode("utf-8"),
                    value=serializer(value, SerializationContext(TOPIC, MessageField.VALUE)),
                )
            remaining = producer.flush(15)
            if remaining:
                raise SystemExit(f"{remaining} messages did not flush to Kafka.")
            print(f"Published {len(snapshot['roads'])} segment observations for interval {tick}.")
            if args.once:
                return
            tick += 1
            time.sleep(max(0.1, args.interval_seconds))
    except KeyboardInterrupt:
        producer.flush(15)
        print("Traffic stream stopped.", file=sys.stderr)


if __name__ == "__main__":
    main()
