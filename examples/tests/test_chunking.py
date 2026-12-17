"""문장은 모두 테스트용으로 지어낸 것이며 실제 법령이 아니다."""
from chunking import chunk_law

LAW = "가상 작업장 규칙"
SOURCE = """
제1조(목적) 이 규칙은 예시 작업장의 기준을 정한다.
제2조(난간) ① 사업주는 다음 각 호의 장소에 난간을 설치해야 한다.
1. 예시 작업 발판의 가장자리로서 사람이 떨어질 수 있는 곳
2. 예시 개구부의 둘레로서 덮개를 설치하기 어려운 곳
3. 예시 통로의 옆면으로서 높이 차이가 있는 곳
② 난간은 정기적으로 점검한다.
제3조 삭제 <2000. 1. 1.>
부칙
제1조(시행일) 이 문장은 적재하지 않는다.
"""


def test_short_article_is_one_chunk_with_header():
    first = chunk_law(LAW, SOURCE, budget=800).chunks[0]
    assert first.text.startswith("[가상 작업장 규칙 제1조(목적)]\n")


def test_long_paragraph_splits_by_item_and_repeats_lead():
    result = chunk_law(LAW, SOURCE, budget=130)
    parts = [c.text for c in result.chunks if c.article_no == "제2조"]
    with_items = [t for t in parts if "1. " in t or "2. " in t or "3. " in t]
    assert len(with_items) >= 2
    assert all("다음 각 호의 장소" in t for t in with_items)
    assert all(len(t) <= 130 for t in parts)
    assert result.lost == []


def test_deleted_article_and_supplement_are_excluded():
    result = chunk_law(LAW, SOURCE)
    assert [c.article_no for c in result.chunks] == ["제1조", "제2조"]
    assert not any("적재하지 않는다" in c.text for c in result.chunks)


def test_oversized_line_is_split_without_losing_text():
    source = "제1조(긴 문장) " + "가나다라 " * 60
    result = chunk_law(LAW, source, budget=60)
    assert len(result.chunks) > 1
    assert all(len(c.text) <= 60 for c in result.chunks)
    body = "".join(c.text.split("\n", 1)[1] for c in result.chunks)
    assert body.replace(" ", "") == "가나다라" * 60


def test_budget_can_be_measured_in_tokens():
    by_words = chunk_law(LAW, SOURCE, budget=20, measure=lambda s: len(s.split()))
    assert all(len(c.text.split()) <= 20 for c in by_words.chunks)
    assert by_words.lost == []
