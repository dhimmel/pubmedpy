import collections
from typing import Any

import lxml.etree


def extract_all(elem: lxml.etree._Element) -> dict[str, Any]:
    """
    Extract a dictionary of all supported fields from a <PubmedArticle> XML element
    """
    result: dict[str, Any] = collections.OrderedDict()
    result.update(extract_identifiers(elem))
    result["journal"] = elem.findtext("MedlineCitation/MedlineJournalInfo/MedlineTA")
    result["journal_nlm_id"] = elem.findtext(
        "MedlineCitation/MedlineJournalInfo/NlmUniqueID"
    )
    result["title"] = elem.findtext("MedlineCitation/Article/ArticleTitle")
    result["publication_date"] = extract_publication_date(elem)
    result["authors"] = extract_authors(elem)
    return result


def extract_identifiers(elem: lxml.etree._Element) -> dict[str, str | None]:
    """
    Exctract a dictionary of identifiers from a <PubmedArticle> XML element
    """
    identifiers: dict[str, str | None] = {}
    renamer = {
        "pubmed": "pmid",
        "pmc": "pmcid",
        "doi": "doi",
    }
    for id_type, id_type_name in renamer.items():
        identifiers[id_type_name] = elem.findtext(
            f"PubmedData/ArticleIdList/ArticleId[@IdType={id_type!r}]"
        )
    if doi := identifiers["doi"]:
        # convert DOIs to all lowercase for standardization
        identifiers["doi"] = doi.lower()
    return identifiers


def extract_publication_date(elem: lxml.etree._Element) -> str | None:
    """
    Select the publication date from a <PubmedArticle> XML element
    """
    dates = [
        date
        for x in elem.findall("MedlineCitation/Article/ArticleDate")
        if (date := _date_elem_to_str(x)) is not None
    ]
    if dates:
        return min(dates)
    pubdate = elem.find("MedlineCitation/Article/Journal/JournalIssue/PubDate")
    return _date_elem_to_str(pubdate)


_month_abbrev_to_int = {
    "Jan": 1,
    "Feb": 2,
    "Mar": 3,
    "Apr": 4,
    "May": 5,
    "Jun": 6,
    "Jul": 7,
    "Aug": 8,
    "Sep": 9,
    "Oct": 10,
    "Nov": 11,
    "Dec": 12,
}


def _int_or_none(text: str | None) -> int | None:
    try:
        return int(text) if text else None
    except ValueError:
        return None


def _date_elem_to_str(elem: lxml.etree._Element | None) -> str | None:
    """
    Convert an XML date object to a string like '2002', '2002-01', or '2002-01-05'.
    """
    if elem is None:
        return None
    year = _int_or_none(elem.findtext("Year"))
    if year is None:
        return None
    month_text = elem.findtext("Month")
    month = _month_abbrev_to_int.get(month_text or "") or _int_or_none(month_text)
    if month is None:
        return f"{year:04d}"
    day = _int_or_none(elem.findtext("Day"))
    if day is None:
        return f"{year:04d}-{month:02d}"
    return f"{year:04d}-{month:02d}-{day:02d}"


def extract_authors(elem: lxml.etree._Element) -> list[dict[str, Any]]:
    """
    Exctract a list of authors from a <PubmedArticle> XML element
    """
    return [
        {
            "fore_name": author_elem.findtext("ForeName"),
            "last_name": author_elem.findtext("LastName"),
            "affiliations": [
                x.text for x in author_elem.findall("AffiliationInfo/Affiliation")
            ],
        }
        for author_elem in elem.findall("MedlineCitation/Article/AuthorList/Author")
    ]
