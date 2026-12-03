"""Read the current traffic state through Confluent Lightning Tables."""

from __future__ import annotations

from pathlib import Path

import requests

DEFAULT_CARD = Path(__file__).resolve().parent.parent / "quickstart-streamhouse/tmp/agentic-pit-decisions-card.env"


def load_card(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


class LightningStateReader:
    def __init__(self, credential_card: Path = DEFAULT_CARD) -> None:
        self.card = load_card(credential_card)
        self.region = self._required("F1_REGION")
        self.catalog = self._required("F1_CATALOG")
        self.database = self._required("F1_DATABASE")
        self.api_key = self._required("F1_RTCE_API_KEY")
        self.api_secret = self._required("F1_RTCE_API_SECRET")
        self.url = f"https://sql.{self.region}.aws.confluent.cloud/query/v1alpha1"

    def _required(self, key: str) -> str:
        value = self.card.get(key)
        if not value:
            raise RuntimeError(f"Credential card is missing {key}.")
        return value

    def rows(self) -> list[dict]:
        response = requests.post(
            self.url,
            auth=(self.api_key, self.api_secret),
            json={
                "catalog_name": self.catalog,
                "database_name": self.database,
                "query": "SELECT * FROM traffic_segment_state ORDER BY event_time_ms DESC LIMIT 200",
            },
            timeout=15,
        )
        if response.status_code != 200:
            raise RuntimeError(f"Lightning query returned HTTP {response.status_code}.")
        result = response.json().get("result", {})
        columns = [column["name"].lower() for column in result.get("schema", {}).get("columns", [])]
        return [dict(zip(columns, row, strict=False)) for row in result.get("data", [])]
