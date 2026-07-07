import google.generativeai as genai

from config import GEMINI_API_KEY, EVIDENCE_WEIGHT
from prompts.synthesizer_prompt import build_synthesizer_prompt

if not GEMINI_API_KEY:
    raise ValueError(".env 파일에서 GEMINI_API_KEY를 찾을 수 없습니다.")
genai.configure(api_key=GEMINI_API_KEY)

FIELD_LABELS = [
    ("efficacy_mechanism", "효능/기전"),
    ("dosage", "섭취량"),
    ("interactions", "상호작용"),
    ("side_effects", "부작용"),
]


def _format_paper_summary(paper: dict) -> str:
    analysis = paper.get("analysis") or {}
    lines = [f"### PMID {paper['pmid']} | {paper['pub_type']} | {paper['year']} | {paper['title']}"]
    for field, label in FIELD_LABELS:
        entry = analysis.get(field, {})
        lines.append(f"- {label}: {entry.get('finding', '정보 없음')}")
    return "\n".join(lines)


def synthesize(ingredient_name: str, papers: list[dict]) -> str:
    """분석 완료된 논문들을 근거수준 순으로 정렬해 원료 단위 종합 리포트 본문을 생성합니다."""
    analyzed = [p for p in papers if p.get("analysis")]
    if not analyzed:
        return "## 관련 연구 없음\n\n분석 가능한 논문을 찾지 못했습니다."

    analyzed.sort(key=lambda p: EVIDENCE_WEIGHT.get(p["pub_type"], 0), reverse=True)
    papers_summary = "\n\n".join(_format_paper_summary(p) for p in analyzed)

    prompt = build_synthesizer_prompt(ingredient_name, len(analyzed), papers_summary)
    model = genai.GenerativeModel("models/gemini-2.5-flash")
    response = model.generate_content(prompt, generation_config={"temperature": 0.1})
    return response.text
