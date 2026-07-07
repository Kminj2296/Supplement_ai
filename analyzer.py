import json
import re

import google.generativeai as genai

from config import GEMINI_API_KEY
from prompts.analyzer_prompt import build_analyzer_prompt

if not GEMINI_API_KEY:
    raise ValueError(".env 파일에서 GEMINI_API_KEY를 찾을 수 없습니다.")
genai.configure(api_key=GEMINI_API_KEY)

FIELDS = ["efficacy_mechanism", "dosage", "interactions", "side_effects"]


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip().lower()


def _is_grounded(quote: str, norm_abstract: str) -> bool:
    """quote 전체가 한 조각이면 그대로, '...'로 이어붙인 인용이면 조각별로 대조합니다."""
    segments = [s for s in re.split(r"\.{3}|…", quote) if s.strip()]
    return all(_normalize(seg) in norm_abstract for seg in segments)


def _apply_grounding_check(data: dict, abstract: str) -> dict:
    """quote가 실제로 초록 원문에 존재하는지 대조해서, 없으면 경고 플래그를 답니다."""
    norm_abstract = _normalize(abstract)
    for field in FIELDS:
        entry = data.get(field) or {"finding": "해당 논문에서 다루지 않음", "quote": None}
        quote = entry.get("quote")
        if quote:
            entry["grounded"] = _is_grounded(quote, norm_abstract)
            if not entry["grounded"]:
                entry["finding"] = f"⚠️ 원문 확인 필요(인용 불일치) — {entry.get('finding', '')}"
        else:
            entry["grounded"] = None
        data[field] = entry
    return data


def analyze_paper(title: str, abstract: str) -> dict:
    """논문 제목·초록을 Gemini로 분석하고, quote 인용을 원문과 대조해 검증합니다."""
    prompt = build_analyzer_prompt(title, abstract)
    model = genai.GenerativeModel("models/gemini-2.5-flash")
    response = model.generate_content(
        prompt,
        generation_config={"temperature": 0, "response_mime_type": "application/json"},
    )
    data = json.loads(response.text)
    return _apply_grounding_check(data, abstract)
