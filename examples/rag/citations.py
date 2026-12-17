"""LLM 답변의 인용 검증 (원본 구현 발췌, 순수 함수).

LLM이 함께 낸 '사용한 근거 번호' 목록은 믿지 않는다. 본문에 적힌 [n]을 코드가 직접 읽는다.
- 문장마다 [n]이 있어야 하고, n은 LLM에 넘긴 근거 범위(1..n_evidence) 안이어야 한다.
- 조건을 어긴 문장은 제거한다. 유효한 인용이 하나도 남지 않으면 호출한 쪽이 거절로 처리한다.

한계: 번호가 범위 안인지 확인할 뿐, 그 근거가 문장을 실제로 뒷받침하는지는 확인하지 못한다.
"""
import re
from dataclasses import dataclass

# 인용 하나: [1] 또는 [1, 2]
RE_CITE = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")
# 문장 하나: 마침표·물음표·느낌표 + 뒤따르는 [n]들까지. '1.5m' 같은 소수점에서는 끊지 않는다
RE_SENTENCE = re.compile(r"[^\n]*?(?:[.!?](?:\s*\[\d+(?:\s*,\s*\d+)*\])*(?=\s|$)|(?=\n|$))")


def _numbers(s: str) -> list[int]:
    return [int(n) for group in RE_CITE.findall(s) for n in re.findall(r"\d+", group)]


def _normalize(s: str) -> str:
    return RE_CITE.sub(lambda m: "".join(f"[{int(n)}]" for n in re.findall(r"\d+", m.group(1))), s)


@dataclass
class CitationCheck:
    answer: str  # 조건을 어긴 문장을 뺀 본문(줄바꿈 유지)
    cited: list[int]  # 남은 본문의 [n] (오름차순, 중복 없음)
    removed: int  # 뺀 문장 수
    ok: bool  # 유효한 인용이 하나라도 남았나


def validate_citations(answer: str, n_evidence: int) -> CitationCheck:
    kept: list[tuple[str, str]] = []  # (앞 문장과 이을 구분자, 문장)
    removed = 0
    prev_end = 0
    for m in RE_SENTENCE.finditer(answer):
        gap = answer[prev_end : m.start()]
        prev_end = m.end()
        sentence = m.group(0).strip()
        if not sentence:
            continue
        nums = _numbers(sentence)
        if not nums or any(not 1 <= n <= n_evidence for n in nums):
            removed += 1
            continue
        kept.append(("\n" if "\n" in gap else " ", _normalize(sentence)))
    text = "".join((sep if i else "") + s for i, (sep, s) in enumerate(kept))
    cited = sorted(set(_numbers(text)))
    return CitationCheck(text, cited, removed, bool(cited))
