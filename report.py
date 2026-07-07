import os
import re
from datetime import date

from config import DISCLAIMER, OUTPUT_DIR, EVIDENCE_WEIGHT


def _build_reference_list(papers: list[dict]) -> str:
    analyzed = [p for p in papers if p.get("analysis")]
    analyzed.sort(key=lambda p: (-EVIDENCE_WEIGHT.get(p["pub_type"], 0), p["year"]), reverse=False)

    lines = []
    for i, p in enumerate(analyzed, 1):
        doi_part = f" · DOI: {p['doi']}" if p.get("doi") else ""
        lines.append(
            f"{i}. {p['authors']}. \"{p['title']}\" *{p['journal']}* ({p['year']}). "
            f"PMID: {p['pmid']}{doi_part} · [{p['pub_type']}]"
        )
    return "\n".join(lines) if lines else "(참고문헌 없음)"


def _count_grounding_warnings(papers: list[dict]) -> int:
    count = 0
    for p in papers:
        analysis = p.get("analysis") or {}
        for field in ("efficacy_mechanism", "dosage", "interactions", "side_effects"):
            if (analysis.get(field) or {}).get("grounded") is False:
                count += 1
    return count


def build_report_markdown(ingredient_name: str, synthesis_md: str, papers: list[dict]) -> str:
    analyzed = [p for p in papers if p.get("analysis")]
    ref_list = _build_reference_list(papers)
    warning_count = _count_grounding_warnings(papers)

    warning_note = (
        f"\n> ⚠️ 자동 검증 결과, 원문과 정확히 대조되지 않는 인용이 {warning_count}건 발견되어 "
        "해당 항목에 표시했습니다. 반드시 원문을 직접 확인하십시오.\n"
        if warning_count else ""
    )

    return f"""> **{DISCLAIMER}**
{warning_note}
# {ingredient_name} 원료 문헌 리서치 리포트

생성일: {date.today().isoformat()} · 분석 논문 수: {len(analyzed)}편

## 목차
1. 원료 개요
2. 효능 및 작용 기전
3. 섭취량 가이드
4. 상호작용
5. 부작용 및 안전성
6. 근거 수준 및 한계
7. 참고문헌

---

{synthesis_md}

---

## 7. 참고문헌

{ref_list}
"""


def _slugify(name: str) -> str:
    return re.sub(r"[^0-9A-Za-z가-힣_-]+", "_", name).strip("_")


def save_report(ingredient_name: str, markdown_text: str) -> str:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    base = os.path.join(OUTPUT_DIR, f"{_slugify(ingredient_name)}_{date.today().isoformat()}")
    md_path = f"{base}.md"
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(markdown_text)

    pdf_path = _try_convert_to_pdf(markdown_text, base)
    return pdf_path or md_path


def _try_convert_to_pdf(markdown_text: str, base_path: str) -> str | None:
    try:
        import markdown as md_lib
        from weasyprint import HTML
    except (ImportError, OSError) as e:
        print(f"   - [정보] PDF 변환 라이브러리를 불러올 수 없어 건너뜁니다 (마크다운 파일만 생성): {e}")
        return None

    html_body = md_lib.markdown(markdown_text, extensions=["tables"])
    html_doc = f"""<html><head><meta charset="utf-8">
    <style>
        body {{ font-family: 'Apple SD Gothic Neo', 'Malgun Gothic', sans-serif; line-height: 1.6; padding: 2em; }}
        blockquote {{ color: #a32d2d; border-left: 3px solid #a32d2d; padding-left: 1em; }}
        h1 {{ border-bottom: 2px solid #333; padding-bottom: 0.3em; }}
    </style></head><body>{html_body}</body></html>"""

    pdf_path = f"{base_path}.pdf"
    try:
        HTML(string=html_doc).write_pdf(pdf_path)
    except Exception as e:
        print(f"   - [정보] PDF 렌더링에 실패해 건너뜁니다 (마크다운 파일만 생성): {e}")
        return None
    return pdf_path
