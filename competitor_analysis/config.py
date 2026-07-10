from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import json


@dataclass(frozen=True)
class Company:
    name: str
    domain: str
    search_url: str | None = None


@dataclass(frozen=True)
class ToolConfig:
    home: Company
    competitors: tuple[Company, ...]


def default_config() -> ToolConfig:
    return ToolConfig(
        home=Company(
            name="Home Depot Canada",
            domain="homedepot.ca",
            search_url="https://www.homedepot.ca/search?q={query}",
        ),
        competitors=(
            Company("RONA", "rona.ca", "https://www.rona.ca/en/search?query={query}"),
            Company("Canadian Tire", "canadiantire.ca", "https://www.canadiantire.ca/en/search-results.html?q={query}"),
            Company("Amazon Canada", "amazon.ca", "https://www.amazon.ca/s?k={query}"),
        ),
    )


def load_config(path: str | Path | None) -> ToolConfig:
    if path is None:
        return default_config()

    data = json.loads(Path(path).read_text(encoding="utf-8"))
    home = Company(**data["home"])
    competitors = tuple(Company(**item) for item in data.get("competitors", []))
    return ToolConfig(home=home, competitors=competitors)
