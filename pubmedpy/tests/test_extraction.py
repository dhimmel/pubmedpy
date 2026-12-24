import pathlib
from typing import Any

import lxml.etree
import pandas
import pytest
import requests

from pubmedpy.efetch import extract_all, extract_publication_date
from pubmedpy.esummary import (
    articles_to_dataframe,
    extract_articles_from_esummaries,
    parse_esummary_pubdates,
)
from pubmedpy.eutilities import download_pubmed_ids, esearch_query
from pubmedpy.xml import iter_extract_elems, iterparse_xml

data_dir = pathlib.Path(__file__).parent.joinpath("data")
esummary_path = data_dir.joinpath("esummary.xml")
efetch_path = data_dir.joinpath("efetch.xml")

pubmed_ids = [
    "27094199",  # Circ Cardiovasc Genet
    "26158728",  # PLoS Comput Biol
    "25648772",  # PeerJ
    "21736753",  # BioData Min
    "25915600",  # Nature Genet
    "20081222",  # Bioinformatics
]


def read_expected_tsv(name: str) -> str:
    return data_dir.joinpath(name).read_text(encoding="utf-8")


def to_tsv(df: pandas.DataFrame) -> str:
    return df.to_csv(index=False, sep="\t", lineterminator="\n")


def test_esearch_query() -> None:
    payload = {"db": "pubmed", "term": " OR ".join(f"{x}[uid]" for x in pubmed_ids)}
    # retmax below the number of results to test pagination
    ids = esearch_query(payload, retmax=4)
    assert sorted(ids) == sorted(pubmed_ids)


def test_esearch_query_too_many_results() -> None:
    """
    NCBI only returns the first 9,999 results of a PubMed query.
    """
    payload = {"db": "pubmed", "term": "cancer"}
    with pytest.raises(RuntimeError, match="9,999"):
        esearch_query(payload, tqdm=None)


def stub_response(
    monkeypatch: pytest.MonkeyPatch, status_code: int, content: bytes
) -> list[dict[str, Any]]:
    """
    Answer requests offline, and return the list of parameters they were made with.
    """
    calls = []

    def get(url: str, params: dict[str, Any]) -> requests.Response:
        calls.append(dict(params))
        response = requests.Response()
        response.status_code = status_code
        response._content = content
        return response

    monkeypatch.setattr(requests, "get", get)
    return calls


def test_esearch_query_http_error(monkeypatch: pytest.MonkeyPatch) -> None:
    stub_response(monkeypatch, 429, b'{"error":"API rate limit exceeded"}')
    with pytest.raises(requests.HTTPError, match="429"):
        esearch_query({"db": "pubmed", "term": "cancer"}, tqdm=None)


def test_esearch_query_caps_retmax(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    With 10,000 results, a page size of 10,000 would never request the last one.
    """
    content = b"<eSearchResult><Count>10000</Count><IdList/></eSearchResult>"
    calls = stub_response(monkeypatch, 200, content)
    payload = {"db": "gene", "term": "cancer"}
    esearch_query(payload, retmax=10_000, sleep=0, tqdm=None)
    assert [(x["retstart"], x["retmax"]) for x in calls] == [(0, 9999), (9999, 9999)]


def test_download_esummary(tmp_path: pathlib.Path) -> None:
    path = tmp_path.joinpath("esummary.xml")
    with path.open("w", encoding="utf-8") as write_file:
        download_pubmed_ids(pubmed_ids, write_file, endpoint="esummary")
    articles = extract_articles_from_esummaries(path)
    assert [str(x["pubmed_id"]) for x in articles] == pubmed_ids
    # citation counts and publication types change over time, but dates and DOIs should not
    by_id = {x["pubmed_id"]: x for x in articles}
    assert by_id[21736753]["doi"] == "10.1186/1756-0381-4-21"
    assert str(by_id[21736753]["published"]) == "2011-07-07"


def test_download_efetch(tmp_path: pathlib.Path) -> None:
    path = tmp_path.joinpath("efetch.xml")
    with path.open("w", encoding="utf-8") as write_file:
        download_pubmed_ids(pubmed_ids, write_file, endpoint="efetch")
    articles = [extract_all(x) for x in iter_extract_elems(path, "PubmedArticle")]
    assert [x["pmid"] for x in articles] == pubmed_ids
    assert articles[0]["publication_date"] == "2016-04"
    assert articles[0]["authors"][0]["last_name"] == "Greene"


def test_download_pubmed_ids_empty(tmp_path: pathlib.Path) -> None:
    with (
        tmp_path.joinpath("empty.xml").open("w") as write_file,
        pytest.raises(ValueError, match="ids is empty"),
    ):
        download_pubmed_ids([], write_file)


def test_extract_from_esummary() -> None:
    articles = extract_articles_from_esummaries(esummary_path, len(pubmed_ids))
    assert len(articles) == len(pubmed_ids)
    assert to_tsv(articles_to_dataframe(articles)) == read_expected_tsv("esummary.tsv")


def test_extract_from_efetch() -> None:
    articles = [
        extract_all(x) for x in iter_extract_elems(efetch_path, "PubmedArticle")
    ]
    assert to_tsv(pandas.DataFrame(articles)) == read_expected_tsv("efetch.tsv")


def test_parse_esummary_pubdates_missing() -> None:
    docsum = lxml.etree.fromstring(
        '<DocSum><Id>1</Id><Item Name="EPubDate" Type="Date">2015 Jan 13</Item></DocSum>'
    )
    pubdates = parse_esummary_pubdates(docsum)
    assert {k: str(v) for k, v in pubdates.items()} == {
        "epub": "2015-01-13",
        "published": "2015-01-13",
    }


def test_extract_publication_date_without_year() -> None:
    article = lxml.etree.fromstring(
        "<PubmedArticle><MedlineCitation><Article>"
        "<ArticleDate><Month>01</Month></ArticleDate>"
        "<ArticleDate><Year>2016</Year><Month>Apr</Month></ArticleDate>"
        "</Article></MedlineCitation></PubmedArticle>"
    )
    assert extract_publication_date(article) == "2016-04"


def test_iterparse_xml() -> None:
    elems = iterparse_xml(esummary_path)
    assert next(elems).tag == "eSummaryResult"
    assert sum(elem.tag == "DocSum" for elem in elems) == len(pubmed_ids)
