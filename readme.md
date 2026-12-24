# Utilities for interacting with NCBI EUtilities relating to PubMed

[![documentation](https://img.shields.io/badge/-Documentation-purple?style=for-the-badge&logo=read-the-docs)](https://git.dhimmel.com/pubmedpy/)
[![pubmedpy on PyPI](https://img.shields.io/pypi/v/pubmedpy.svg?color=blue&style=for-the-badge)](https://pypi.org/project/pubmedpy)

`pubmedpy` is a Python 3 package for interacting with [PubMed's E-Utilities API](https://www.ncbi.nlm.nih.gov/books/NBK25501/) as well as the [PubMed Central OAI-PMH Service](https://pmc.ncbi.nlm.nih.gov/tools/oai/).

## Installation

pubmedpy requires Python 3.11 or newer.
Install the latest release from [PyPI](https://pypi.org/project/pubmedpy/) or the development version from GitHub:

```shell
# latest release
pip install pubmedpy

# development version
pip install git+https://github.com/dhimmel/pubmedpy.git
```

## Usage

```python
from pubmedpy.eutilities import download_pubmed_ids, esearch_query
from pubmedpy.esummary import articles_to_dataframe, extract_articles_from_esummaries

# find PubMed IDs, up to the 9,999 results that NCBI returns for a query
pubmed_ids = esearch_query({"db": "pubmed", "term": "himmelstein ds[author]"})

# download their summaries and extract a table of articles
with open("esummary.xml", "w", encoding="utf-8") as write_file:
    download_pubmed_ids(pubmed_ids, write_file, endpoint="esummary")
articles = extract_articles_from_esummaries("esummary.xml")
article_df = articles_to_dataframe(articles)
```

See the [documentation](https://git.dhimmel.com/pubmedpy/) for all functions.

## Development

```shell
# install the package and its dev dependency group
uv sync

# install git hooks
uv run prek install

# run all prek checks
uv run prek run --all-files

# run tests, which query NCBI
uv run pytest

# build the documentation in docs/pubmedpy
uv run --group docs pdoc --html --output-dir=docs pubmedpy
```

Releases are created on [GitHub](https://github.com/dhimmel/pubmedpy/releases).
The [release action](https://github.com/dhimmel/pubmedpy/actions/workflows/release.yml) builds the distribution and uploads it to [PyPI](https://pypi.org/project/pubmedpy/) using [trusted publishing](https://docs.pypi.org/trusted-publishers/).
The package version is automatically generated from the git tag by [`setuptools-scm`](https://github.com/pypa/setuptools-scm).

## Projects

This package was created while working on <https://github.com/greenelab/iscb-diversity>.
However, it draws on code and experience from several pre-existing projects.
Parts of the codebase derive from or supported the following analyses:

<!--
# generated the following references using
manubot cite --render --format=markdown \
  url:https://greenelab.github.io/iscb-diversity-manuscript/ \
  url:https://blog.dhimmel.com/citation-styles/ \
  url:https://blog.dhimmel.com/history-of-delays/ \
  url:https://blog.dhimmel.com/plos-and-publishing-delays/
-->

1. **Analysis of ISCB honorees and keynotes reveals disparities**  
Trang T. Le, Daniel S. Himmelstein, Ariel A. Hippen Anderson, Matthew R. Gazzara, Casey S. Greene  
*Manubot* (2020-01-30) <https://greenelab.github.io/iscb-diversity-manuscript/>

2. **On author versus numeric citation styles**  
Daniel Himmelstein  
*Satoshi Village* (2018-03-12) <https://blog.dhimmel.com/citation-styles/>

3. **The history of publishing delays**  
Daniel Himmelstein  
*Satoshi Village* (2016-02-10) <https://blog.dhimmel.com/history-of-delays/>

4. **Publication delays at PLOS and 3,475 other journals**  
Daniel Himmelstein  
*Satoshi Village* (2015-06-29) <https://blog.dhimmel.com/plos-and-publishing-delays/>
