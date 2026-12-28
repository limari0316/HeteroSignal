"""Transparent multilingual rule-based economic text signals.

Language is supplied by source metadata; this module does not perform language
detection. Unsupported languages raise an explicit error instead of silently
applying the English lexicon.
"""

from __future__ import annotations

import pandas as pd

from heterosignal.text_signals import DEFAULT_LEXICON, extract_text_signals

DEFAULT_MULTILINGUAL_LEXICONS: dict[str, dict[str, dict[str, tuple[str, ...]]]] = {
    "en": DEFAULT_LEXICON,
    "fr": {
        "inflation_pressure": {
            "positive": ("hausse des prix", "pression inflationniste", "augmentation des prix", "pression sur les prix"),
            "negative": ("désinflation", "recul de l'inflation", "inflation en baisse", "stabilité des prix"),
        },
        "labour_weakness": {
            "positive": ("hausse du chômage", "pertes d'emplois", "licenciements", "marché du travail fragile", "hausse du chômage"),
            "negative": ("création d'emplois", "emploi en hausse", "baisse du chômage"),
        },
        "economic_slowdown": {
            "positive": ("ralentissement économique", "contraction économique", "baisse de la production", "faiblesse de la demande", "croissance ralentit"),
            "negative": ("reprise économique", "expansion de la production"),
        },
    },
    "es": {
        "inflation_pressure": {
            "positive": ("presión inflacionaria", "aumento de los precios", "presiones sobre los precios"),
            "negative": ("desinflación", "descenso de la inflación", "estabilidad de precios"),
        },
        "labour_weakness": {
            "positive": ("aumento del desempleo", "pérdida de empleo", "pérdida de puestos de trabajo", "despidos", "debilidad del mercado laboral"),
            "negative": ("creación de empleo", "descenso del desempleo", "aumento del empleo"),
        },
        "economic_slowdown": {
            "positive": ("desaceleración económica", "contracción económica", "caída de la producción", "debilidad de la demanda"),
            "negative": ("recuperación económica", "expansión de la producción"),
        },
    },
    "it": {
        "inflation_pressure": {
            "positive": ("pressioni inflazionistiche", "aumento dei prezzi", "pressioni sui prezzi"),
            "negative": ("disinflazione", "calo dell'inflazione", "stabilità dei prezzi"),
        },
        "labour_weakness": {
            "positive": ("aumento della disoccupazione", "perdita di posti di lavoro", "licenziamenti", "debolezza del mercato del lavoro"),
            "negative": ("creazione di posti di lavoro", "calo della disoccupazione", "crescita dell'occupazione"),
        },
        "economic_slowdown": {
            "positive": ("rallentamento economico", "contrazione economica", "calo della produzione", "debolezza della domanda"),
            "negative": ("ripresa economica", "espansione della produzione"),
        },
    },
    "de": {
        "inflation_pressure": {
            "positive": ("inflationsdruck", "preisdruck", "anstieg der verbraucherpreise", "steigende erzeugerpreise", "steigende energiepreise"),
            "negative": ("disinflation", "rückgang der inflation", "preisstabilität"),
        },
        "labour_weakness": {
            "positive": ("anstieg der arbeitslosigkeit", "stellenabbau", "entlassungen", "schwäche am arbeitsmarkt"),
            "negative": ("beschäftigungswachstum", "rückgang der arbeitslosigkeit", "zunahme der beschäftigung"),
        },
        "economic_slowdown": {
            "positive": ("wirtschaftsabschwung", "wirtschaftliche kontraktion", "rückgang der produktion", "schwache nachfrage"),
            "negative": ("wirtschaftliche erholung", "anstieg der produktion"),
        },
    },
    "sv": {
        "inflation_pressure": {
            "positive": ("inflationstryck", "stigande priser", "ökande priser", "prisökningar"),
            "negative": ("lägre inflation", "fallande inflation", "prisstabilitet", "disinflation"),
        },
        "labour_weakness": {
            "positive": ("ökad arbetslöshet", "stigande arbetslöshet", "förlorade arbetstillfällen", "varsel", "svag arbetsmarknad"),
            "negative": ("ökad sysselsättning", "minskad arbetslöshet", "fler arbetstillfällen"),
        },
        "economic_slowdown": {
            "positive": ("ekonomisk avmattning", "ekonomisk nedgång", "minskad produktion", "svag efterfrågan"),
            "negative": ("ekonomisk återhämtning", "ökad produktion"),
        },
    },
}


# Expanded, phrase-level vocabulary. These additions follow the category and
# polarity design used by economic/financial lexicons (e.g. Loughran–McDonald),
# but are curated for macroeconomic releases rather than copied wholesale.
# Generic topic words are deliberately excluded to limit false positives.
_EXTENDED_TERMS: dict[str, dict[str, dict[str, tuple[str, ...]]]] = {
    "en": {
        "inflation_pressure": {
            "positive": ("core inflation remained elevated", "headline inflation accelerated", "inflation exceeded expectations", "energy prices increased", "food prices rose", "services inflation remained persistent", "wage pressures intensified", "price growth accelerated", "inflationary risks increased", "inflation expectations remain elevated", "producer prices increased", "import prices rose"),
            "negative": ("core inflation moderated", "headline inflation slowed", "inflation came in below expectations", "energy prices declined", "food prices eased", "services inflation moderated", "wage pressures eased", "price growth slowed", "inflation risks receded", "producer prices declined", "import prices fell"),
        },
        "labour_weakness": {
            "positive": ("unemployment increased", "unemployment continued to rise", "payroll employment declined", "employment losses", "vacancies fell", "job vacancies declined", "labour market deteriorated", "labor market deteriorated", "hours worked declined", "redundancy announcements", "participation rate declined", "hiring activity weakened"),
            "negative": ("unemployment continued to fall", "payroll employment increased", "employment expanded", "vacancies increased", "labour market strengthened", "labor market strengthened", "hours worked increased", "hiring activity improved", "employment remained resilient"),
        },
        "economic_slowdown": {
            "positive": ("real gdp declined", "quarterly gdp contracted", "industrial output declined", "manufacturing output fell", "retail sales declined", "household consumption weakened", "business investment fell", "export volumes declined", "economic activity weakened", "business confidence deteriorated", "demand contracted", "recession risks increased"),
            "negative": ("real gdp increased", "quarterly gdp expanded", "industrial output increased", "manufacturing output rose", "retail sales increased", "household consumption strengthened", "business investment increased", "export volumes increased", "economic activity strengthened", "business confidence improved", "demand expanded"),
        },
    },
    "fr": {
        "inflation_pressure": {
            "positive": ("inflation sous jacente reste élevée", "inflation globale accélère", "inflation supérieure aux attentes", "hausse des prix de l'énergie", "hausse des prix alimentaires", "persistance de l'inflation des services", "pressions salariales accrues", "accélération des prix à la consommation", "hausse des prix à la production", "augmentation des prix à l'importation"),
            "negative": ("reflux de l'inflation sous jacente", "ralentissement de l'inflation", "inflation inférieure aux attentes", "baisse des prix de l'énergie", "recul des prix alimentaires", "modération de l'inflation des services", "atténuation des tensions salariales", "ralentissement des prix à la consommation", "baisse des prix à la production"),
        },
        "labour_weakness": {
            "positive": ("le chômage augmente", "hausse du taux de chômage", "recul de l'emploi salarié", "destruction d'emplois", "baisse des offres d'emploi", "dégradation du marché du travail", "baisse des heures travaillées", "recul de l'activité de recrutement", "hausse des licenciements"),
            "negative": ("le chômage diminue", "baisse du taux de chômage", "progression de l'emploi salarié", "créations nettes d'emplois", "hausse des offres d'emploi", "amélioration du marché du travail", "hausse des heures travaillées"),
        },
        "economic_slowdown": {
            "positive": ("recul du produit intérieur brut", "contraction du pib", "baisse de la production industrielle", "recul de la production manufacturière", "baisse des ventes au détail", "affaiblissement de la consommation des ménages", "recul de l'investissement des entreprises", "baisse des volumes exportés", "dégradation du climat des affaires", "contraction de la demande", "risque de récession accru"),
            "negative": ("hausse du produit intérieur brut", "hausse de la production industrielle", "progression des ventes au détail", "reprise de la consommation des ménages", "hausse de l'investissement des entreprises", "amélioration du climat des affaires", "expansion de la demande"),
        },
    },
    "es": {
        "inflation_pressure": {
            "positive": ("inflación subyacente elevada", "la inflación se aceleró", "inflación por encima de las expectativas", "aumento de los precios de la energía", "subida de los precios de los alimentos", "persistencia de la inflación de los servicios", "presiones salariales intensas", "aceleración de los precios al consumo", "aumento de los precios de producción", "subida de los precios de importación"),
            "negative": ("moderación de la inflación subyacente", "la inflación se desaceleró", "inflación por debajo de las expectativas", "descenso de los precios de la energía", "bajada de los precios de los alimentos", "moderación de la inflación de los servicios", "disminución de las presiones salariales", "descenso de los precios de producción"),
        },
        "labour_weakness": {
            "positive": ("el desempleo aumentó", "aumento de la tasa de paro", "caída del empleo", "pérdida de puestos de trabajo", "descenso de las vacantes", "deterioro del mercado laboral", "reducción de las horas trabajadas", "debilidad de la contratación", "aumento de los despidos"),
            "negative": ("el desempleo disminuyó", "descenso de la tasa de paro", "aumento del empleo", "creación neta de empleo", "aumento de las vacantes", "mejora del mercado laboral", "aumento de las horas trabajadas"),
        },
        "economic_slowdown": {
            "positive": ("descenso del producto interior bruto", "contracción del pib", "caída de la producción industrial", "descenso de la producción manufacturera", "caída de las ventas minoristas", "debilidad del consumo de los hogares", "descenso de la inversión empresarial", "caída de los volúmenes de exportación", "deterioro de la confianza empresarial", "contracción de la demanda", "aumento del riesgo de recesión"),
            "negative": ("aumento del producto interior bruto", "aumento de la producción industrial", "aumento de las ventas minoristas", "fortalecimiento del consumo de los hogares", "aumento de la inversión empresarial", "mejora de la confianza empresarial", "expansión de la demanda"),
        },
    },
    "de": {
        "inflation_pressure": {
            "positive": ("kerninflation bleibt erhöht", "gesamtinflation beschleunigt sich", "inflation über den erwartungen", "steigende energiepreise", "steigende lebensmittelpreise", "anhaltende dienstleistungsinflation", "verstärkter lohndruck", "beschleunigter preisanstieg", "steigende erzeugerpreise", "höhere importpreise"),
            "negative": ("kerninflation geht zurück", "inflation verlangsamt sich", "inflation unter den erwartungen", "sinkende energiepreise", "rückläufige lebensmittelpreise", "nachlassende dienstleistungsinflation", "nachlassender lohndruck", "sinkende erzeugerpreise", "rückläufige importpreise"),
        },
        "labour_weakness": {
            "positive": ("arbeitslosigkeit steigt", "anstieg der arbeitslosenquote", "rückgang der beschäftigung", "stellenabbau", "rückgang offener stellen", "verschlechterung am arbeitsmarkt", "rückgang der geleisteten arbeitsstunden", "schwächere einstellungstätigkeit", "zunehmende entlassungen"),
            "negative": ("arbeitslosigkeit sinkt", "rückgang der arbeitslosenquote", "beschäftigung steigt", "zunahme offener stellen", "verbesserung am arbeitsmarkt", "mehr geleistete arbeitsstunden", "stärkere einstellungstätigkeit"),
        },
        "economic_slowdown": {
            "positive": ("rückgang des bruttoinlandsprodukts", "bip schrumpft", "rückgang der industrieproduktion", "rückgang der fertigungsproduktion", "sinkende einzelhandelsumsätze", "schwächerer privater konsum", "rückgang der unternehmensinvestitionen", "sinkende exportvolumen", "verschlechterung des geschäftsklimas", "nachfrage schrumpft", "steigendes rezessionsrisiko"),
            "negative": ("anstieg des bruttoinlandsprodukts", "bip wächst", "anstieg der industrieproduktion", "steigende einzelhandelsumsätze", "stärkerer privater konsum", "zunahme der unternehmensinvestitionen", "verbesserung des geschäftsklimas", "nachfrage wächst"),
        },
    },
    "sv": {
        "inflation_pressure": {
            "positive": ("kärninflationen är fortsatt hög", "inflationen accelererade", "inflationen över förväntningarna", "stigande energipriser", "stigande livsmedelspriser", "ihållande tjänsteinflation", "ökade lönetryck", "snabbare prisökningar", "stigande producentpriser", "högre importpriser"),
            "negative": ("kärninflationen avtog", "inflationen bromsade in", "inflationen under förväntningarna", "sjunkande energipriser", "fallande livsmedelspriser", "avtagande tjänsteinflation", "minskat lönetryck", "sjunkande producentpriser", "lägre importpriser"),
        },
        "labour_weakness": {
            "positive": ("arbetslösheten ökade", "stigande arbetslöshetstal", "sysselsättningen minskade", "förlust av arbetstillfällen", "färre lediga jobb", "försvagad arbetsmarknad", "minskade arbetade timmar", "svagare rekrytering", "ökade uppsägningar"),
            "negative": ("arbetslösheten minskade", "sjunkande arbetslöshetstal", "sysselsättningen ökade", "fler lediga jobb", "stärkt arbetsmarknad", "ökade arbetade timmar", "starkare rekrytering"),
        },
        "economic_slowdown": {
            "positive": ("bruttonationalprodukten minskade", "bnp krympte", "industriproduktionen minskade", "tillverkningsproduktionen föll", "detaljhandeln minskade", "hushållens konsumtion försvagades", "företagsinvesteringarna minskade", "exportvolymerna föll", "företagsförtroendet försämrades", "efterfrågan krympte", "ökad risk för recession"),
            "negative": ("bruttonationalprodukten ökade", "bnp växte", "industriproduktionen ökade", "detaljhandeln ökade", "hushållens konsumtion stärktes", "företagsinvesteringarna ökade", "företagsförtroendet förbättrades", "efterfrågan ökade"),
        },
    },
}

for _language, _categories in _EXTENDED_TERMS.items():
    for _category, _polarities in _categories.items():
        for _polarity, _phrases in _polarities.items():
            _existing = DEFAULT_MULTILINGUAL_LEXICONS[_language][_category][_polarity]
            DEFAULT_MULTILINGUAL_LEXICONS[_language][_category][_polarity] = tuple(
                dict.fromkeys((*_existing, *_phrases))
            )


def _normalise_language(value: object) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Every document must have an explicit language code")
    return value.strip().lower().replace("_", "-").split("-", maxsplit=1)[0]


def extract_multilingual_text_signals(
    documents: pd.DataFrame,
    *,
    text_column: str = "text",
    id_column: str = "document_id",
    language_column: str = "language",
    lexicons: dict[str, dict[str, dict[str, tuple[str, ...]]]] | None = None,
) -> pd.DataFrame:
    """Apply the matching language lexicon to each document."""
    required = {text_column, id_column, language_column}
    missing = required.difference(documents.columns)
    if missing:
        raise ValueError(f"Documents are missing columns: {sorted(missing)}")
    if documents[id_column].isna().any():
        raise ValueError("Document IDs cannot be missing")

    selected_lexicons = lexicons or DEFAULT_MULTILINGUAL_LEXICONS
    selected_columns = [id_column, text_column, language_column]
    if "title" in documents.columns:
        selected_columns.append("title")
    working = documents[selected_columns].copy()
    working["_language"] = working[language_column].map(_normalise_language)
    unsupported = sorted(set(working["_language"]) - set(selected_lexicons))
    if unsupported:
        raise ValueError(f"Unsupported language codes: {unsupported}")

    frames: list[pd.DataFrame] = []
    for language, group in working.groupby("_language", sort=False):
        extractor_columns = [id_column, text_column]
        if "title" in group.columns:
            extractor_columns.append("title")
        signals = extract_text_signals(
            group[extractor_columns],
            text_column=text_column,
            id_column=id_column,
            lexicon=selected_lexicons[language],
            context_column="title" if "title" in group.columns else None,
        )
        frames.append(signals)

    if not frames:
        return pd.DataFrame(
            columns=[
                id_column,
                "inflation_pressure",
                "labour_weakness",
                "economic_slowdown",
                "inflation_pressure_risk_matches",
                "inflation_pressure_resilience_matches",
                "labour_weakness_risk_matches",
                "labour_weakness_resilience_matches",
                "economic_slowdown_risk_matches",
                "economic_slowdown_resilience_matches",
                "matched_terms",
                "matched_terms_by_category",
                "positive_terms_by_category",
                "negative_terms_by_category",
                "signal_count",
                "positive_signal_count",
                "negative_signal_count",
                "context_flags_by_category",
                "document_context_flags",
                "context_flag_count",
                "context_review_required",
            ]
        )

    combined = pd.concat(frames, ignore_index=True)
    order = {document_id: index for index, document_id in enumerate(working[id_column])}
    combined["_order"] = combined[id_column].map(order)
    return combined.sort_values("_order").drop(columns="_order").reset_index(drop=True)
