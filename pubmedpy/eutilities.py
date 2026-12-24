import collections
import logging
import time
from collections.abc import Sequence
from typing import IO, Any

import lxml.etree
import requests
import tqdm

from .utils import TqdmType


def esearch_query(
    payload: dict[str, Any],
    retmax: int = 9999,
    sleep: float = 0.34,
    tqdm: TqdmType | None = tqdm.tqdm,
) -> list[str]:
    """
    Return identifiers using the ESearch E-utility.

    Set `tqdm=tqdm.notebook.tqdm` to use the tqdm notebook interface.
    Set `tqdm=None` to disable the progress bar.

    NCBI only returns the first 9,999 results for PubMed and PMC queries.
    A `RuntimeError` is raised when a query matches more than that.
    Split such queries into smaller ones, for example by publication date.
    """
    # NCBI silently caps retmax at 9,999 for PubMed, so a larger page could skip results
    retmax = min(retmax, 9999)
    url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
    payload["rettype"] = "xml"
    payload["retmax"] = retmax
    payload["retstart"] = 0
    ids: list[str] = []
    count = 1
    progress_bar = None
    while payload["retstart"] < count:
        response = requests.get(url, params=payload)
        response.raise_for_status()
        tree = lxml.etree.fromstring(response.content)
        count_text = tree.findtext("Count")
        if count_text is None:
            raise RuntimeError(f"ESearch query failed: {tree.findtext('ERROR')}")
        count = int(count_text)
        if tqdm and progress_bar is None:
            progress_bar = tqdm(total=count, unit="ids")
        add_ids = [id_.text or "" for id_ in tree.findall("IdList/Id")]
        ids += add_ids
        payload["retstart"] += retmax
        if progress_bar is not None:
            progress_bar.update(len(add_ids))
        time.sleep(sleep)
    if progress_bar is not None:
        progress_bar.close()
    return ids


def download_pubmed_ids(
    ids: Sequence[str | int],
    write_file: IO[str],
    endpoint: str = "esummary",
    retmax: int = 100,
    retmin: int = 20,
    sleep: float = 0.34,
    error_sleep: float = 10,
    tqdm: TqdmType = tqdm.tqdm,
) -> None:
    """
    Submit an ESummary or EFetch query for PubMed records and write results as xml
    to write_file.

    Set `tqdm=tqdm.notebook.tqdm` to use the tqdm notebook interface.
    """
    # Base URL for PubMed's esummary eutlity
    url = f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/{endpoint}.fcgi"

    # Set up progress stats
    n_total = len(ids)
    if n_total == 0:
        raise ValueError("ids is empty")
    successive_errors = 0
    progress_bar = tqdm(total=n_total, unit="articles")
    root_tag = None

    # Set up queue
    idq = collections.deque()
    for i in range(0, len(ids), retmax):
        idq.append(ids[i : i + retmax])

    # Query until the queue is empty
    while idq:
        time.sleep(sleep)
        id_subset = idq.popleft()
        id_subset_len = len(id_subset)

        # Perform eutilities API request
        id_string = ",".join(map(str, id_subset))
        payload = {"db": "pubmed", "id": id_string, "rettype": "xml"}
        try:
            response = requests.get(url, params=payload)
            response.raise_for_status()
            tree = lxml.etree.fromstring(response.content)
            successive_errors = 0
        except Exception as e:
            successive_errors += 1
            logging.warning(
                f"{successive_errors} successive error: {id_subset_len} IDs"
                f"[{id_subset[0]} … {id_subset[-1]}] threw {e}"
            )
            if id_subset_len >= retmin * 2:
                mid = len(id_subset) // 2
                idq.appendleft(id_subset[:mid])
                idq.appendleft(id_subset[mid:])
            else:
                idq.appendleft(id_subset)
            time.sleep(error_sleep * successive_errors)
            continue

        # Write XML to file
        if root_tag is None:
            root_tag = tree.tag
            write_file.write(f"<{root_tag}>\n")
        for elem in tree:
            xml_str = lxml.etree.tostring(elem, encoding="unicode")
            write_file.write(xml_str.rstrip() + "\n")

        # Report progress
        progress_bar.update(id_subset_len)

    progress_bar.close()
    # Write final line of XML
    write_file.write(f"</{root_tag}>\n")
