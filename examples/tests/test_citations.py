import pytest

from citations import validate_citations


def test_valid_citations_are_kept_and_normalized():
    check = validate_citations("난간을 설치합니다 [1, 2].\n덮개도 씁니다. [2]", n_evidence=2)
    assert check.answer == "난간을 설치합니다 [1][2].\n덮개도 씁니다. [2]"
    assert check.cited == [1, 2] and check.ok


@pytest.mark.parametrize("bad", ["근거 없는 문장입니다.", "없는 번호입니다 [3].", "영 번호입니다 [0]."])
def test_sentence_without_valid_citation_is_removed(bad):
    check = validate_citations(f"맞는 문장입니다 [1]. {bad}", n_evidence=2)
    assert check.answer == "맞는 문장입니다 [1]." and check.removed == 1


def test_decimal_point_does_not_split_sentence():
    assert validate_citations("높이 1.5m 이상입니다 [1].", 1).removed == 0


def test_no_valid_citation_is_not_ok():
    assert not validate_citations("그럴듯하지만 근거가 없습니다.", 5).ok
