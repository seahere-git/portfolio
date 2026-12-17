# Enterprise AI Portfolio

**AI 에이전트 서비스 접목 그룹웨어**를 설계·개발한 개인 프로젝트를 정리한 저장소입니다.
사진대지 문서 생성, 법령 근거를 인용하는 RAG 질의응답, 사람이 승인하는 AI 초안, 데이터 파이프라인과 배포까지 다룹니다.

> 전체 소스코드는 비공개입니다. 이 저장소에는 설명 문서, 핵심 원리를 다시 구성한 예제 코드, 평가 결과, 화면 이미지(샘플 데이터·개발 PC 실행 화면·예시)만 있습니다.

## 풀려고 한 문제

- 현장 사진을 문서 서식에 손으로 옮기고 형식마다 다시 만드는 반복 작업
- 법령 조문과 시행일을 직접 찾아 확인하는 부담
- AI를 업무에 쓸 때 필요한 **근거, 검증, 승인, 기록**

## 개인 프로젝트와 범위

요구사항, 설계, 구현 지시와 검토, 테스트, 배포 구성을 혼자 진행했습니다(2026년 11~12월, AI 코딩 도구 Claude Code 사용).
로컬 Docker에서 개발·검증했으며 **기업 운영 실적이나 업무 개선 수치는 없습니다.**

## 기술 스택

| 영역 | 기술 |
|---|---|
| Backend | Python 3.12, FastAPI, SQLAlchemy 2, Alembic, Pydantic |
| Frontend | React 19, TypeScript, Vite |
| Data · Search | PostgreSQL 18, pgvector, pg_trgm, pandas, Parquet |
| AI | Anthropic API(`claude-haiku-5-5`), multilingual-e5-base(int8 ONNX, CPU) |
| Document | python-hwpx, openpyxl, WeasyPrint, Pillow |
| DevOps | Docker Compose, nginx, GitHub Actions, self-hosted runner, Prometheus, Grafana |

## 핵심 서비스와 구현 상태

`Validated` 테스트·평가로 확인 · `Implemented` 구현, 실환경 확인 필요 · `Planned` 코드 없음

| 서비스 | 내용 | 상태 |
|---|---|---|
| [데이터 파이프라인](docs/03-data-pipeline.md) | 법령 구조 보존 청킹, 판 확인, 임베딩 적재 | Validated |
| [RAG 질의응답](docs/04-rag-service.md) | Hybrid Search(RRF), 인용 검증, 거절 | Validated |
| [AI 초안·승인 Workflow](docs/05-ai-workflow.md) | 메모 → 초안 → 검증 → 사람 승인 → 기록 | Validated |
| [문서 자동화](docs/06-document-automation.md) | 사진대지 HWPX·XLSX·PDF, 리비전 | Validated |
| [AI 데이터 관리](docs/07-ai-data-management.md) | 판본·조문 비교·사용 현황 조회(조회 전용) | Validated |
| [유통 매출 분석](docs/08-retail-sales-analytics.md) | 공개 데이터 약 107만 행 정제·집계·조회 | Validated |
| 메일 위젯 | IMAP 읽기 전용 | Implemented |
| [상품정보 모듈](docs/14-roadmap.md) | 공개 가격 데이터 수집·분석, 단일 Agent | Planned |

AI 기능은 **고정 순서 Workflow**입니다. 자율 Agent, Multi-Agent, MCP는 구현하지 않았습니다.

## 아키텍처

```mermaid
flowchart LR
    U["사용자"] --> W["nginx + React"] --> A["FastAPI"]
    A --> DB[("PostgreSQL<br/>pgvector · pg_trgm")]
    A --> EMB["로컬 Embedding"]
    A --> FS["파일 저장소"]
    A --> ADB[("분석 DB<br/>읽기 전용")]
    A -- "질문·메모 + 법령 근거" --> LLM["외부 LLM API"]
    P["Prometheus · Grafana"] --> A
```

## 데이터와 AI 서비스 흐름

```mermaid
flowchart LR
    subgraph ING["적재 (CLI)"]
        S["법령 원문"] --> V["판 확인"] --> C["구조 보존 청킹"] --> E["임베딩"] --> DB[("청크 · 벡터")]
    end
    subgraph SVC["서비스"]
        Q["질문 · 메모"] --> H["Keyword + Vector<br/>RRF"] --> L["LLM<br/>구조화 응답"] --> CK["스키마·인용 검증"] --> HU["사람 확인"]
    end
    DB --> H
```

## 기술적 특징

- **LLM 출력을 믿지 않는 구조**: 스키마 검증 → 1회 재시도 → 문장 단위 인용 검증 → 실패하면 거절
- **조용히 틀리는 데이터 막기**: 옛 판·본문 누락·배치 못 한 줄이 있으면 적재 거부, 동시 적재 잠금
- **데이터 경계**: 외부 LLM 호출 지점 1곳, 임베딩은 로컬
- **사람 승인**: AI 결과는 초안이며 본인이 적용해야 반영
- **AI와 프로그램의 분리**: 문서 생성은 AI 없이 프로그램으로 수행(같은 입력이면 같은 배치)
- **결정 기록**: 과적합 위험이 있어 검색 튜닝을 하지 않은 것까지 [기록](docs/13-technical-decisions.md)

## 테스트와 AI 평가

| 소프트웨어 테스트 (2026-12-17 재실행) | 결과 |
|---|---|
| API(pytest, SQLite) | 568 통과, 12 건너뜀 |
| 화면 로직 | 44 통과 |
| 분석 파이프라인 | 73 통과 |
| [이 저장소의 예제](examples/README.md) | 26 통과 |

| 검색 방식 (2026-12-07, 20문항) | hit@5 | MRR |
|---|---|---|
| keyword | 100% | 0.975 |
| vector | 80% | 0.723 |
| hybrid(기본) | 100% | 0.896 |

**전문가 검수 전 참고값**이며, 이 데이터에서는 hybrid가 keyword보다 낫다고 말할 수 없습니다.
조건, 답변 평가, 실패 사례, 한계는 [평가 보고서](evaluation/rag-evaluation-report.md)에 있습니다.

## 보안과 운영

Google 로그인과 권한 분리, 사용자별 호출 한도와 실행 기록, 사진 위치정보 제거, 배포 전 백업과 실패 시 되돌리기, 복원 시험을 구현했습니다.
개인정보 자동 마스킹, 경보 발송, 무중단 배포는 **없습니다.** → [보안](docs/10-security-and-governance.md) · [DevOps](docs/11-devops-and-deployment.md)

## 서비스 화면

샘플 데이터(Mock 응답)로 만든 화면입니다. 답변 문장은 실제 LLM 출력이 아닙니다.

| 홈 | 답변과 근거 |
|---|---|
| ![홈 화면](screenshots/dashboard/01-home.png) | ![답변과 근거](screenshots/rag/01-answer.png) |

| AI 초안 | 사진 배치 (사진 자리는 예시) |
|---|---|
| ![AI 초안 패널](screenshots/ai-workflow/01-draft-panel.png) | ![사진 배치](screenshots/document-automation/01-photo-layout.png) |

## 문서

| | |
|---|---|
| [01 개요](docs/01-project-overview.md) | [08 유통 매출 분석](docs/08-retail-sales-analytics.md) |
| [02 아키텍처](docs/02-system-architecture.md) | [09 평가와 테스트](docs/09-evaluation-and-testing.md) |
| [03 데이터 파이프라인](docs/03-data-pipeline.md) | [10 보안과 Governance](docs/10-security-and-governance.md) |
| [04 RAG 서비스](docs/04-rag-service.md) | [11 DevOps와 배포](docs/11-devops-and-deployment.md) |
| [05 AI 초안·승인 Workflow](docs/05-ai-workflow.md) | [12 AI-Assisted Development](docs/12-ai-assisted-development.md) |
| [06 문서 자동화](docs/06-document-automation.md) | [13 기술적 의사결정](docs/13-technical-decisions.md) |
| [07 AI 데이터 관리](docs/07-ai-data-management.md) | [14 Roadmap](docs/14-roadmap.md) |

그 밖에 [예제 코드](examples/README.md), [평가](evaluation/README.md), [사용 안내](manuals/user-guide.md), [화면 목록](screenshots/README.md).

## 진행 상황과 다음 단계

핵심 기능은 로컬 환경에서 동작합니다. 다음 과제는 **평가의 전문가 검수**, 판본 승인 절차, 전송 전 마스킹이며, 상품정보 모듈은 설계 단계입니다. → [Roadmap](docs/14-roadmap.md)

## 데이터 출처

- 법령: 국가법령정보센터
- 매출 분석: [UCI Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii), CC BY 4.0 (정제·가공)

라이선스는 아직 정하지 않았습니다.
