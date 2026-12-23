"""Discover and shortlist official statistical tables for the next ingestion stage.

This records catalog metadata only; it does not claim that observations have
been downloaded or harmonised.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from heterosignal.sdmx import SDMXClient
from heterosignal.statistical_adapters import extract_cbs_tables, extract_sdmx_dataflows

KEYWORDS = (
    "gross domestic product", "gdp", "consumer price", "inflation",
    "employment", "unemployment", "labour market", "labor market",
    "industrial production", "international trade", "exports", "imports",
    "wages", "earnings", "household consumption", "business confidence",
    "produit intérieur brut", "pib", "indice des prix", "prix à la consommation",
    "inflation", "chômage", "emploi", "marché du travail", "production industrielle",
    "commerce extérieur", "exportations", "importations", "salaires",
    "consommation des ménages", "comptes nationaux", "conjoncture",
    "arbeitslosigkeit", "beschäftigung", "verbraucherpreise", "bruttoinlandsprodukt",
    "werkloosheid", "werkgelegenheid", "consumentenprijzen",
)


def _matches(text: str) -> bool:
    normalized = text.casefold()
    return any(keyword in normalized for keyword in KEYWORDS)


def _catalogue_record(source: dict[str, Any], client: SDMXClient) -> dict[str, Any]:
    url = source["discovery_url"]
    record: dict[str, Any] = {
        "source_id": source["source_id"],
        "organization": source["organization"],
        "country": source["country"],
        "catalogue_url": url,
    }
    try:
        if source["source_id"] == "cbs_statline":
            payload, response = client.fetch_json(
                url, accept=source.get("accept", "application/json"),
                headers=source.get("headers"),
            )
            if not isinstance(payload, dict):
                raise ValueError("CBS catalogue response must be a JSON object")
            tables = extract_cbs_tables(payload)
            searchable = tables.fillna("").astype(str)
            mask = searchable.apply(
                lambda row: _matches(" ".join(row.tolist())), axis=1
            )
            selected = tables.loc[mask].copy()
            preferred = [
                "Identifier", "Title", "ShortDescription", "ApiUrl",
                "Frequency", "Period", "Updated",
            ]
            columns = [column for column in preferred if column in selected.columns]
            selected = selected[columns].head(100)
            record.update({
                "status": "success",
                "http_status": response.status_code,
                "catalogue_entries": int(len(tables)),
                "matched_entries": int(mask.sum()),
                "selected_entries": selected.astype(object).where(selected.notna(), None).to_dict("records"),
            })
        else:
            root, response = client.fetch_xml(
                url, accept=source.get("accept", "application/vnd.sdmx.structure+xml;version=2.1"),
                headers=source.get("headers"),
            )
            flows = extract_sdmx_dataflows(root)
            selected = [
                flow for flow in flows
                if _matches(flow.get("name", "") + " " + flow.get("dataflow_id", ""))
            ]
            record.update({
                "status": "success",
                "http_status": response.status_code,
                "catalogue_entries": len(flows),
                "matched_entries": len(selected),
                "selected_entries": selected[:100],
            })
    except Exception as exc:
        record.update({
            "status": "error",
            "error_type": type(exc).__name__,
            "error": str(exc)[:500],
        })
    return record


def discover(config_path: Path, output_path: Path) -> dict[str, Any]:
    config = json.loads(config_path.read_text(encoding="utf-8"))
    client = SDMXClient(timeout=90)
    sources = [_catalogue_record(source, client) for source in config["sources"]]
    result = {
        "dataset_name": "heterosignal_official_api_catalogue_discovery",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "selection_keywords": list(KEYWORDS),
        "catalogue_search_note": "Multilingual title matching is used for English, French, German and Dutch catalogue labels.",
        "sources": sources,
        "note": (
            "Catalogue discovery only. Selected entries are candidates, not "
            "validated indicator mappings or downloaded observations."
        ),
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(result, indent=2, ensure_ascii=False, default=str) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "generated_at_utc": result["generated_at_utc"],
        "sources": [{
            "source_id": item["source_id"],
            "status": item["status"],
            "catalogue_entries": item.get("catalogue_entries"),
            "matched_entries": item.get("matched_entries"),
            "error": item.get("error"),
        } for item in sources],
    }, indent=2, ensure_ascii=False))
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Discover official statistical API catalogues.")
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    discover(args.config, args.output)


if __name__ == "__main__":
    main()
