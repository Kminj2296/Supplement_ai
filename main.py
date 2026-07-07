import argparse

from analyzer import analyze_paper
from report import build_report_markdown, save_report
from sources.pubmed import fetch_details, search_pubmed
from storage import get_papers, get_unanalyzed_pmids, init_db, save_analysis, save_paper
from synthesizer import synthesize


def run(ingredient: str, max_papers: int, year_range: str | None, evidence_only: bool):
    print(f"🚀 '{ingredient}' 원료 문헌 리서치를 시작합니다...")
    init_db()

    print("[1/4] PubMed 검색 중...")
    pmids = search_pubmed(ingredient, max_results=max_papers, year_range=year_range, evidence_only=evidence_only)
    if not pmids:
        print("   - 검색된 논문이 없습니다. 원료명을 영문으로 다시 시도해보세요.")
        return
    print(f"   - {len(pmids)}편의 논문을 찾았습니다.")

    print("[2/4] 초록·메타데이터 수집 중...")
    details = fetch_details(pmids)
    for paper in details:
        save_paper(ingredient, paper)
    papers_by_pmid = {p["pmid"]: p for p in details}

    print("[3/4] 논문별 분석 중 (신규 논문만)...")
    pending = get_unanalyzed_pmids(ingredient)
    print(f"   - {len(pending)}편 신규 분석 필요 (이미 분석된 논문은 캐시에서 재사용)")
    for i, pmid in enumerate(pending, 1):
        paper = papers_by_pmid.get(pmid)
        if not paper:
            continue
        print(f"     - ({i}/{len(pending)}) PMID {pmid}: {paper['title'][:50]}...")
        try:
            analysis = analyze_paper(paper["title"], paper["abstract"])
            save_analysis(pmid, ingredient, analysis)
        except Exception as e:
            print(f"       [경고] 분석 실패, 건너뜀: {e}")

    print("[4/4] 원료 단위 종합 및 리포트 생성 중...")
    all_papers = get_papers(ingredient)
    synthesis_md = synthesize(ingredient, all_papers)
    report_md = build_report_markdown(ingredient, synthesis_md, all_papers)
    output_path = save_report(ingredient, report_md)

    print(f"\n🎉 리포트 생성 완료: {output_path}")
    print("   ⚠️ 고객에게 전달하기 전에 반드시 사람이 내용을 검수하세요.")


def main():
    parser = argparse.ArgumentParser(description="건기식 원료 문헌 리서치 자동화")
    parser.add_argument("--ingredient", required=True, help="원료명 (영문 권장, 예: PQQ, Ashwagandha)")
    parser.add_argument("--max-papers", type=int, default=30, help="검색할 최대 논문 수")
    parser.add_argument("--years", default=None, help="연도 범위 필터, 예: 2015-2025")
    parser.add_argument(
        "--evidence-only", action="store_true",
        help="메타분석/체계적 문헌고찰/RCT만 검색 (근거 수준 높은 논문만)",
    )
    args = parser.parse_args()
    run(args.ingredient, args.max_papers, args.years, args.evidence_only)


if __name__ == "__main__":
    main()
