import pytest

from approval import Conflict, NotFound, Workflow, validate_draft

OWNER, OTHER, ADMIN = 1, 2, 9


def test_checks_without_valid_reference_are_dropped():
    draft = validate_draft("난간이 없었다 [1].", [("검토 필요", [1]), ("지어낸 근거", [7]), ("근거 없음", [])], n_evidence=2)
    assert draft.record_text == "난간이 없었다."
    assert draft.checks == [("검토 필요", [1])] and draft.ok


def test_empty_or_too_long_draft_is_rejected():
    assert not validate_draft("  ", [], 1).ok
    assert not validate_draft("가" * 501, [], 1).ok


def test_only_owner_can_decide_and_only_once():
    flow = Workflow()
    run = flow.record(OWNER, "answered")
    with pytest.raises(NotFound):
        flow.set_outcome(run.id, OTHER, "accepted")
    flow.set_outcome(run.id, OWNER, "accepted")
    flow.set_outcome(run.id, OWNER, "accepted")  # 같은 값 재전송은 성공
    with pytest.raises(Conflict):
        flow.set_outcome(run.id, OWNER, "discarded")


def test_refused_run_cannot_be_accepted():
    flow = Workflow()
    run = flow.record(OWNER, "refused")
    with pytest.raises(Conflict):
        flow.set_outcome(run.id, OWNER, "accepted")


def test_admin_sees_only_accepted_drafts_in_completed_reports():
    flow = Workflow()
    used, unused = flow.record(OWNER, "answered"), flow.record(OWNER, "answered")
    flow.set_outcome(used.id, OWNER, "accepted")
    flow.save_report(100, OWNER, [used.id, unused.id], status="draft")
    assert flow.visible(ADMIN, is_admin=True) == []
    flow.save_report(100, OWNER, [used.id, unused.id], status="saved")
    assert flow.visible(ADMIN, is_admin=True) == [used.id]
    assert flow.visible(OTHER, is_admin=False) == []
