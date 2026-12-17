from hybrid_rank import Doc, article_refs, fuse

A, B, C = Doc(1, "제10조"), Doc(2, "제11조"), Doc(3, "제12조")


def test_found_by_both_methods_ranks_first():
    result = fuse("난간 높이", keyword=[A, B], vector=[C, B])
    assert result[0].chunk_id == 2
    assert (result[0].keyword_rank, result[0].vector_rank) == (2, 2)
    assert result[0].score == round(2 / 62, 6)


def test_explicit_article_number_goes_to_top():
    assert fuse("제 12 조 내용", keyword=[A, B], vector=[A, C])[0].chunk_id == 3


def test_not_yet_effective_version_ranks_below_current():
    future, current = Doc(1, "제10조", is_future=True), Doc(2, "제10조")
    assert [r.chunk_id for r in fuse("질문", keyword=[future], vector=[current])] == [2, 1]


def test_article_refs_with_branch_number():
    assert article_refs("제33조의2와 제 4 조") == ["제33조의2", "제4조"]
