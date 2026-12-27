"""Broad multilingual macro-topic coverage, separate from directional signals.

This layer detects whether an RSS title/summary mentions a macroeconomic topic.
It does not infer whether conditions are improving or deteriorating.
"""

from __future__ import annotations

import pandas as pd

from heterosignal.text_signals import _contains_phrase, _normalise_text

MACRO_TOPIC_LEXICONS: dict[str, dict[str, tuple[str, ...]]] = {
    "en": {
        "inflation_prices": ("inflation", "consumer prices", "producer prices", "price index", "cost of living", "prices"),
        "labour_employment": ("unemployment", "employment", "labour market", "labor market", "wages", "payroll", "job vacancies"),
        "output_activity": ("gross domestic product", "gdp", "economic activity", "economic growth", "industrial production", "manufacturing", "output", "business activity"),
        "trade_external": ("international trade", "exports", "imports", "trade balance", "current account", "foreign trade"),
        "investment_business": ("business investment", "fixed investment", "capital expenditure", "foreign direct investment", "investment", "business confidence"),
        "household_demand": ("household consumption", "consumer spending", "retail sales", "consumer confidence", "household expenditure", "domestic demand"),
    },
    "fr": {
        "inflation_prices": ("inflation", "prix a la consommation", "prix a la production", "indice des prix", "cout de la vie", "prix"),
        "labour_employment": ("chomage", "emploi", "marche du travail", "salaires", "masse salariale", "offres d'emploi"),
        "output_activity": ("produit interieur brut", "pib", "activite economique", "production industrielle", "industrie manufacturiere", "production"),
        "trade_external": ("commerce international", "exportations", "importations", "balance commerciale", "compte courant", "commerce exterieur"),
        "investment_business": ("investissement des entreprises", "formation brute de capital", "depenses d'investissement", "investissement direct etranger", "investissement", "climat des affaires"),
        "household_demand": ("consommation des menages", "depenses de consommation", "ventes au detail", "confiance des consommateurs", "demande interieure"),
    },
    "es": {
        "inflation_prices": ("inflacion", "precios al consumo", "precios de produccion", "indice de precios", "costo de vida", "precios"),
        "labour_employment": ("desempleo", "paro", "empleo", "mercado laboral", "salarios", "vacantes"),
        "output_activity": ("producto interior bruto", "pib", "actividad economica", "produccion industrial", "manufactura", "produccion"),
        "trade_external": ("comercio internacional", "exportaciones", "importaciones", "balanza comercial", "cuenta corriente", "comercio exterior"),
        "investment_business": ("inversion empresarial", "formacion bruta de capital", "gasto de capital", "inversion extranjera directa", "inversion", "confianza empresarial"),
        "household_demand": ("consumo de los hogares", "gasto de los consumidores", "ventas minoristas", "confianza del consumidor", "demanda interna"),
    },
    "it": {
        "inflation_prices": ("inflazione", "prezzi al consumo", "prezzi alla produzione", "indice dei prezzi", "costo della vita", "prezzi"),
        "labour_employment": ("disoccupazione", "occupazione", "mercato del lavoro", "salari", "retribuzioni", "posti vacanti"),
        "output_activity": ("prodotto interno lordo", "pil", "attivita economica", "produzione industriale", "manifattura", "produzione"),
        "trade_external": ("commercio internazionale", "esportazioni", "importazioni", "bilancia commerciale", "conto corrente", "commercio estero"),
        "investment_business": ("investimenti delle imprese", "formazione lorda di capitale", "spese in conto capitale", "investimenti diretti esteri", "investimenti", "fiducia delle imprese"),
        "household_demand": ("consumi delle famiglie", "spesa dei consumatori", "vendite al dettaglio", "fiducia dei consumatori", "domanda interna"),
    },
    "de": {
        "inflation_prices": ("inflation", "verbraucherpreise", "erzeugerpreise", "preisindex", "lebenshaltungskosten", "preise"),
        "labour_employment": ("arbeitslosigkeit", "beschaftigung", "arbeitsmarkt", "lohne", "entgelte", "offene stellen"),
        "output_activity": ("bruttoinlandsprodukt", "bip", "wirtschaftliche aktivitat", "industrieproduktion", "verarbeitendes gewerbe", "produktion"),
        "trade_external": ("internationaler handel", "exporte", "importe", "handelsbilanz", "leistungsbilanz", "aussenhandel"),
        "investment_business": ("unternehmensinvestitionen", "bruttoanlageinvestitionen", "investitionsausgaben", "auslandische direktinvestitionen", "investitionen", "geschaftsklima"),
        "household_demand": ("privater konsum", "konsumausgaben", "einzelhandelsumsatze", "verbrauchervertrauen", "inlandische nachfrage"),
    },
    "sv": {
        "inflation_prices": ("inflation", "konsumentpriser", "producentpriser", "prisindex", "levnadskostnader", "priser"),
        "labour_employment": ("arbetsloshet", "sysselsattning", "arbetsmarknad", "loner", "lediga jobb"),
        "output_activity": ("bruttonationalprodukt", "bnp", "ekonomisk aktivitet", "industriproduktion", "tillverkningsindustri", "produktion"),
        "trade_external": ("internationell handel", "export", "import", "handelsbalans", "bytesbalans", "utrikeshandel"),
        "investment_business": ("foretagsinvesteringar", "bruttoinvesteringar", "kapitalutgifter", "utlandska direktinvesteringar", "investeringar", "affarsklimat"),
        "household_demand": ("hushallens konsumtion", "konsumtionsutgifter", "detaljhandel", "konsumentfortroende", "inhemsk efterfragan"),
    },
}

TOPIC_COLUMNS = tuple(MACRO_TOPIC_LEXICONS["en"].keys())


def extract_macro_topic_coverage(
    documents: pd.DataFrame,
    *,
    text_column: str = "text",
    id_column: str = "document_id",
    language_column: str = "language",
) -> pd.DataFrame:
    """Return topic-presence flags and matched topic terms per document."""
    required = {text_column, id_column, language_column}
    missing = required.difference(documents.columns)
    if missing:
        raise ValueError(f"Documents are missing columns: {sorted(missing)}")
    if documents[id_column].isna().any():
        raise ValueError("Document IDs cannot be missing")

    rows: list[dict[str, object]] = []
    for _, record in documents.iterrows():
        language_value = record[language_column]
        if not isinstance(language_value, str) or not language_value.strip():
            raise ValueError("Every document must have an explicit language code")
        language = language_value.strip().lower().replace("_", "-").split("-", maxsplit=1)[0]
        if language not in MACRO_TOPIC_LEXICONS:
            raise ValueError(f"Unsupported language codes: {[language]}")
        text = _normalise_text(record[text_column])
        row: dict[str, object] = {id_column: record[id_column]}
        matched: dict[str, list[str]] = {}
        for topic, phrases in MACRO_TOPIC_LEXICONS[language].items():
            terms = [phrase for phrase in phrases if _contains_phrase(text, _normalise_text(phrase))]
            row[f"topic_{topic}"] = int(bool(terms))
            matched[topic] = terms
        row["macro_topics_matched"] = matched
        row["macro_topic_count"] = sum(row[f"topic_{topic}"] for topic in TOPIC_COLUMNS)
        row["has_macro_topic"] = int(row["macro_topic_count"] > 0)
        rows.append(row)
    columns = [id_column, *(f"topic_{topic}" for topic in TOPIC_COLUMNS),
               "macro_topics_matched", "macro_topic_count", "has_macro_topic"]
    return pd.DataFrame(rows, columns=columns)
