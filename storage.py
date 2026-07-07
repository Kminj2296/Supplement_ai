import json
import sqlite3
from contextlib import contextmanager

from config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS papers (
    pmid TEXT NOT NULL,
    ingredient TEXT NOT NULL,
    title TEXT,
    authors TEXT,
    journal TEXT,
    year TEXT,
    doi TEXT,
    abstract TEXT,
    pub_type TEXT,
    analysis_json TEXT,
    PRIMARY KEY (pmid, ingredient)
);
"""


@contextmanager
def _connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with _connect() as conn:
        conn.execute(SCHEMA)


def save_paper(ingredient: str, paper: dict):
    """논문 메타데이터를 저장(또는 갱신)합니다. 분석 결과는 건드리지 않습니다."""
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO papers (pmid, ingredient, title, authors, journal, year, doi, abstract, pub_type)
            VALUES (:pmid, :ingredient, :title, :authors, :journal, :year, :doi, :abstract, :pub_type)
            ON CONFLICT(pmid, ingredient) DO UPDATE SET
                title=excluded.title, authors=excluded.authors, journal=excluded.journal,
                year=excluded.year, doi=excluded.doi, abstract=excluded.abstract, pub_type=excluded.pub_type
            """,
            {**paper, "ingredient": ingredient},
        )


def save_analysis(pmid: str, ingredient: str, analysis: dict):
    with _connect() as conn:
        conn.execute(
            "UPDATE papers SET analysis_json = ? WHERE pmid = ? AND ingredient = ?",
            (json.dumps(analysis, ensure_ascii=False), pmid, ingredient),
        )


def get_papers(ingredient: str) -> list[dict]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM papers WHERE ingredient = ?", (ingredient,)
        ).fetchall()
    papers = []
    for row in rows:
        paper = dict(row)
        paper["analysis"] = json.loads(paper["analysis_json"]) if paper["analysis_json"] else None
        papers.append(paper)
    return papers


def get_unanalyzed_pmids(ingredient: str) -> list[str]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT pmid FROM papers WHERE ingredient = ? AND analysis_json IS NULL", (ingredient,)
        ).fetchall()
    return [row["pmid"] for row in rows]
