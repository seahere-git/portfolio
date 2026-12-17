# 예제 코드

비공개 프로젝트의 핵심 원리를 **작게 다시 구성한 코드**입니다. 전체 소스가 아닙니다.
API Key, DB, 모델 파일, 유료 서비스 없이 실행됩니다. 안의 법령 문장은 테스트용으로 지어낸 것입니다.

## 실행

Python 3.12에서 저장소 루트 기준입니다. 필요한 패키지는 pytest뿐입니다.

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r examples/requirements.txt
python -m pytest examples/tests -q
```

2026-12-17 개발 PC에서 26개 통과를 확인했습니다.

## 목록

| 파일 | 목적 | 원본과의 관계 | 테스트 |
|---|---|---|---|
| [data-pipeline/chunking.py](data-pipeline/chunking.py) | 조·항·호 구조를 지키는 청킹과 원문 손실 검사 | 재구성(핵심만) | [test_chunking.py](tests/test_chunking.py) |
| [rag/hybrid_rank.py](rag/hybrid_rank.py) | RRF 결합, 조문 번호 인식 | 발췌·단순화 | [test_hybrid_rank.py](tests/test_hybrid_rank.py) |
| [rag/citations.py](rag/citations.py) | 문장 단위 인용 검증 | 발췌 | [test_citations.py](tests/test_citations.py) |
| [rag/structured_output.py](rag/structured_output.py) | 응답 검증, 재시도, 거절 | 재구성 | [test_structured_output.py](tests/test_structured_output.py) |
| [ai-workflow/approval.py](ai-workflow/approval.py) | 초안 검증, 적용·폐기, 열람 범위 | 재구성(DB 대신 메모리) | [test_approval.py](tests/test_approval.py) |

## 입력과 출력 예

**청킹**: 예산을 넘는 항은 호 단위로 나누고 항 문장을 반복해 붙입니다.

```text
입력: 제2조(난간) ① 사업주는 다음 각 호의 장소에 난간을 설치해야 한다. / 1. … / 2. … / 3. …
출력: [가상 작업장 규칙 제2조(난간)]\n① 사업주는 …\n1. …
      [가상 작업장 규칙 제2조(난간)]\n① 사업주는 …\n2. …
```

**순위 결합**: keyword `[A, B]`, vector `[C, B]` → 두 방식에 모두 나온 B가 1위.

**인용 검증**: 근거가 2개일 때
`"맞는 문장입니다 [1]. 없는 번호입니다 [3]."` → `"맞는 문장입니다 [1]."`

**응답 검증**: 깨진 JSON이 두 번이면 `error`, 근거가 0건이면 LLM을 부르지 않고 `refused`.

**승인**: 남의 초안에 적용을 요청하면 `NotFound`, 이미 적용한 초안을 폐기하면 `Conflict`.

## 실제 서비스와 다른 점

- 청킹: 편·장·절 경로, 토크나이저 토큰 예산, 별표, PDF 띄어쓰기 복원, 시행 예정 표시를 뺐습니다.
- 검색: 실제로는 PostgreSQL(pg_trgm·pgvector) 질의 결과를 결합합니다.
- 응답 검증: 실제로는 Pydantic과 Anthropic API의 구조화 출력을 사용합니다.
- 승인: 실제로는 DB에 저장하고 FastAPI의 인증과 함께 동작합니다.

따라서 예제 테스트 통과가 그룹웨어의 검증을 대신하지 않습니다.
