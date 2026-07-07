import os
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")  # None이면 analyzer/synthesizer 호출 시점에 에러 발생

NCBI_API_KEY = os.getenv("NCBI_API_KEY")  # 없어도 동작 (rate limit만 낮음)
NCBI_EMAIL = os.getenv("NCBI_EMAIL", "")  # NCBI 권장 사항

DB_PATH = os.path.join(os.path.dirname(__file__), "cache.db")
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "output")

DISCLAIMER = (
    "본 자료는 학술 문헌 요약이며, 식약처 제출용 공식 근거자료나 "
    "의료적 조언이 아닙니다. 실제 인허가 신청 시에는 반드시 원문을 "
    "직접 확인하고 전문가의 검토를 거치시기 바랍니다."
)

CATEGORIES = ["효능·기전", "섭취량", "상호작용", "부작용"]

EVIDENCE_WEIGHT = {
    "Meta-Analysis": 4,
    "Systematic Review": 4,
    "Randomized Controlled Trial": 3,
    "Review": 2,
    "Observational Study": 1,
    "Case Report": 1,
    "Unknown": 0,
}
