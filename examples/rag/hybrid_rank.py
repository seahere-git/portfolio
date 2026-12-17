"""하이브리드 검색의 순위 결합: Reciprocal Rank Fusion (원본 로직 발췌·단순화).

키워드 점수(0~2)와 벡터 점수(코사인)는 단위가 다르므로 점수 대신 순위를 합친다.
    점수 = Σ 1 / (60 + 순위)
질문이 '제N조'를 직접 가리키면 그 조를 맨 위로, 시행 전인 판은 현행판 아래로 둔다.
"""
import re
from collections.abc import Sequence
from dataclasses import dataclass

RRF_K = 60
ARTICLE_BOOST = 1.0
FUTURE_PENALTY = 0.0005  # RRF 점수는 순위 한 칸 차이가 약 0.0003
RE_ARTICLE_REF = re.compile(r"제\s*(\d+)\s*조(?:\s*의\s*(\d+))?")


@dataclass(frozen=True)
class Doc:
    chunk_id: int
    article_no: str
    is_future: bool = False


@dataclass(frozen=True)
class Ranked:
    chunk_id: int
    score: float
    keyword_rank: int | None
    vector_rank: int | None


def article_refs(question: str) -> list[str]:
    """'제 33 조', '제33조의2' → ['제33조', '제33조의2']"""
    return [f"제{m.group(1)}조" + (f"의{m.group(2)}" if m.group(2) else "") for m in RE_ARTICLE_REF.finditer(question)]


def fuse(question: str, keyword: Sequence[Doc], vector: Sequence[Doc], top_k: int = 5) -> list[Ranked]:
    """keyword·vector는 각 검색 방식의 결과를 좋은 순서대로 담은 목록이다."""
    refs = set(article_refs(question))
    docs: dict[int, Doc] = {}
    ranks: list[dict[int, int]] = []
    for hits in (keyword, vector):
        ranks.append({doc.chunk_id: rank for rank, doc in enumerate(hits, 1)})
        docs.update({doc.chunk_id: doc for doc in hits})

    results: list[Ranked] = []
    for chunk_id, doc in docs.items():
        kw, vec = ranks[0].get(chunk_id), ranks[1].get(chunk_id)
        score = sum(1.0 / (RRF_K + r) for r in (kw, vec) if r)
        if doc.article_no in refs:
            score += ARTICLE_BOOST
        if doc.is_future:
            score -= FUTURE_PENALTY
        results.append(Ranked(chunk_id, round(score, 6), kw, vec))
    return sorted(results, key=lambda r: (-r.score, r.chunk_id))[:top_k]
