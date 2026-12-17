"""AI 초안의 검증 · 사람 승인 · 열람 범위 (공개용 재구성, DB 대신 메모리).

- AI 결과는 초안이다. 사람이 '적용'해야 업무 값이 바뀐다.
- 근거 번호가 없거나 범위 밖인 확인 항목은 버린다.
- 적용·폐기는 본인만, 한 번만 기록한다. 남의 기록은 존재 자체를 알리지 않는다.
- 관리자도 남의 기록은 '작성 완료 보고서에 들어간 적용된 초안'만 본다.
"""
import re
from dataclasses import dataclass, field
from typing import Literal

MAX_RECORD_CHARS = 500
COMPLETED = ("saved", "generated")
RE_CITE = re.compile(r"\s*(?:\[\d+(?:\s*,\s*\d+)*\])+(?=[\s.,!?;:)]|$)")

Outcome = Literal["pending", "accepted", "discarded"]


class NotFound(Exception):
    pass


class Conflict(Exception):
    pass


@dataclass(frozen=True)
class Draft:
    record_text: str
    checks: list[tuple[str, list[int]]]
    ok: bool


def validate_draft(record_text: str, checks: list[tuple[str, list[int]]], n_evidence: int) -> Draft:
    record = RE_CITE.sub("", record_text).strip()  # 보고서 본문에는 [n]을 넣지 않는다
    kept = []
    for text, refs in checks:
        clean, numbers = RE_CITE.sub("", text).strip(), sorted(set(refs))
        if clean and numbers and all(1 <= n <= n_evidence for n in numbers):
            kept.append((clean, numbers))
    return Draft(record, kept, bool(record) and len(record) <= MAX_RECORD_CHARS)


@dataclass
class Run:
    id: int
    user_id: int
    status: Literal["answered", "refused", "error"]
    outcome: Outcome = "pending"
    report_id: int | None = None


@dataclass
class Workflow:
    runs: dict[int, Run] = field(default_factory=dict)
    report_status: dict[int, str] = field(default_factory=dict)

    def record(self, user_id: int, status: Literal["answered", "refused", "error"]) -> Run:
        run = Run(len(self.runs) + 1, user_id, status)  # 실패·거절도 기록한다
        self.runs[run.id] = run
        return run

    def set_outcome(self, run_id: int, user_id: int, outcome: Literal["accepted", "discarded"]) -> Run:
        run = self.runs.get(run_id)
        if run is None or run.user_id != user_id:
            raise NotFound("실행 기록을 찾을 수 없습니다.")
        if run.status != "answered":
            raise Conflict("초안이 만들어진 기록만 적용·폐기할 수 있습니다.")
        if run.outcome not in ("pending", outcome):
            raise Conflict("이미 적용·폐기가 기록된 초안입니다.")
        run.outcome = outcome
        return run

    def save_report(self, report_id: int, user_id: int, run_ids: list[int], status: str) -> None:
        """보고서를 저장할 때, 그 안에 들어간 본인의 적용 초안만 연결한다."""
        self.report_status[report_id] = status
        for run_id in run_ids:
            run = self.runs.get(run_id)
            if run and run.user_id == user_id and run.outcome == "accepted" and run.report_id in (None, report_id):
                run.report_id = report_id

    def visible(self, viewer_id: int, is_admin: bool) -> list[int]:
        def can_see(run: Run) -> bool:
            if run.user_id == viewer_id:
                return True
            done = run.report_id is not None and self.report_status.get(run.report_id) in COMPLETED
            return is_admin and run.outcome == "accepted" and done

        return [run.id for run in self.runs.values() if can_see(run)]
