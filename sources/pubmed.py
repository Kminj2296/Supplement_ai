import time
import xml.etree.ElementTree as ET

import requests

from config import NCBI_API_KEY, NCBI_EMAIL

BASE_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
REQUEST_INTERVAL = 0.11 if NCBI_API_KEY else 0.35  # API 키 있으면 10req/s, 없으면 3req/s 여유있게


def _common_params() -> dict:
    params = {"db": "pubmed", "retmode": "json"}
    if NCBI_API_KEY:
        params["api_key"] = NCBI_API_KEY
    if NCBI_EMAIL:
        params["email"] = NCBI_EMAIL
    return params


def search_pubmed(query: str, max_results: int = 30, year_range: str | None = None,
                   evidence_only: bool = False) -> list[str]:
    """원료명으로 PubMed를 검색해 PMID 목록을 반환합니다."""
    term = query
    if year_range:
        start, end = year_range.split("-")
        term += f' AND ("{start}"[PDAT] : "{end}"[PDAT])'
    if evidence_only:
        term += ' AND (meta-analysis[pt] OR systematic review[pt] OR randomized controlled trial[pt])'

    params = _common_params()
    params.update({"term": term, "retmax": max_results, "sort": "relevance"})

    resp = requests.get(f"{BASE_URL}/esearch.fcgi", params=params, timeout=30)
    resp.raise_for_status()
    time.sleep(REQUEST_INTERVAL)
    return resp.json().get("esearchresult", {}).get("idlist", [])


def _text(node, tag, default=""):
    found = node.find(tag)
    return found.text if found is not None and found.text else default


def _extract_pub_type(article_node) -> str:
    pub_types = [pt.text for pt in article_node.findall(".//PublicationTypeList/PublicationType") if pt.text]
    priority = ["Meta-Analysis", "Systematic Review", "Randomized Controlled Trial", "Review"]
    for p in priority:
        if p in pub_types:
            return p
    return pub_types[0] if pub_types else "Unknown"


def fetch_details(pmids: list[str]) -> list[dict]:
    """PMID 목록에 대해 제목·저자·초록·메타데이터를 조회합니다."""
    if not pmids:
        return []

    params = _common_params()
    params.pop("retmode")
    params.update({"id": ",".join(pmids), "retmode": "xml"})

    resp = requests.get(f"{BASE_URL}/efetch.fcgi", params=params, timeout=60)
    resp.raise_for_status()
    time.sleep(REQUEST_INTERVAL)

    root = ET.fromstring(resp.content)
    papers = []
    for article in root.findall(".//PubmedArticle"):
        pmid = _text(article, ".//PMID")
        title = _text(article, ".//ArticleTitle", "제목 없음")

        abstract_parts = article.findall(".//Abstract/AbstractText")
        abstract = "\n".join(a.text for a in abstract_parts if a.text) or ""

        authors = []
        for author in article.findall(".//AuthorList/Author"):
            last = _text(author, "LastName")
            fore = _text(author, "ForeName")
            if last:
                authors.append(f"{fore} {last}".strip())

        journal = _text(article, ".//Journal/Title", "")
        year = _text(article, ".//JournalIssue/PubDate/Year", "")
        if not year:
            medline_date = _text(article, ".//JournalIssue/PubDate/MedlineDate", "")
            year = medline_date[:4] if medline_date else ""

        doi = ""
        for eid in article.findall(".//ArticleIdList/ArticleId"):
            if eid.get("IdType") == "doi":
                doi = eid.text or ""

        papers.append({
            "pmid": pmid,
            "title": title,
            "authors": ", ".join(authors),
            "journal": journal,
            "year": year,
            "doi": doi,
            "abstract": abstract,
            "pub_type": _extract_pub_type(article),
        })
    return papers
