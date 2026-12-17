# 02. 시스템 아키텍처

## 전체 구성

```mermaid
flowchart LR
    U["사용자 브라우저"] --> W["nginx<br/>React 화면 · Reverse Proxy"]
    W --> A["FastAPI"]
    A --> DB[("PostgreSQL 18<br/>pgvector · pg_trgm")]
    A --> FS["파일 저장소<br/>사진 · 생성 문서"]
    A --> EMB["Embedding Model<br/>ONNX · CPU"]
    A --> ADB[("분석 DB<br/>읽기 전용 계정")]
    A -- "질문 또는 메모 + 법령 근거" --> LLM["외부 LLM API"]
    A --> IDP["Google OAuth"]
    A --> MAIL["메일 서버<br/>IMAP 읽기 전용"]
    B["Backup 컨테이너"] --> DB
    P["Prometheus"] --> A
    P --> E["postgres_exporter"] --> DB
    G["Grafana"] --> P
```

Prometheus·Grafana는 필요할 때만 켜는 선택 구성입니다.

## 구성 요소

| 계층 | 기술 | 역할 |
|---|---|---|
| Frontend | React 19, TypeScript, Vite | 화면. 서버는 JSON API만 제공 |
| Backend | Python 3.12, FastAPI, SQLAlchemy 2, Alembic, Pydantic | 업무 로직, 인증, AI Workflow |
| Database | PostgreSQL 18, pgvector, pg_trgm | 업무 데이터, 청크·벡터, 실행 기록 |
| AI | Anthropic SDK(`claude-haiku-5-5`), multilingual-e5-base(int8 ONNX) | 생성 / 임베딩 |
| Document | python-hwpx, openpyxl, WeasyPrint, Pillow | 사진 처리, 문서 생성 |
| Infra | Docker Compose, nginx, GitHub Actions, Container Registry | 실행, CI, 배포 |
| Observability | Prometheus, Grafana OSS | 지표, 경보 규칙, Dashboard |

## 대표 API

일부만 적었습니다. `/health`를 제외한 API는 로그인(세션 쿠키)이 필요하며, 로그인하지 않으면 401입니다.

| 메서드 · 경로 | 역할 | 권한 | 주요 오류 |
|---|---|---|---|
| `GET /api/rag/search` | LLM 없이 검색(keyword·vector·hybrid) | 로그인 | 400 임베딩 사용 불가, 422 |
| `POST /api/rag/ask` | 근거를 인용한 답변 | 로그인 | 422, 429 한도, 502 LLM 실패, 503 미설정 |
| `POST /api/rag/field-record-draft` | 메모 → 초안과 확인 항목 | 로그인 | 422, 429, 502, 503 |
| `GET /api/rag/queries` | 최근 실행 기록 50건 | 본인. 관리자는 완료 보고서에 적용된 초안도 조회 | |
| `PATCH /api/rag/queries/{id}` | 초안 적용·폐기 기록 | 본인 | 404, 409 상태 충돌, 422 초안이 아닌 기록 |
| `GET /api/photo-sheet/templates` | 서식과 입력 필드 정의 | 로그인 | |
| `POST /api/photos` | 사진 업로드와 처리 | 로그인 | 읽지 못한 파일은 파일별 오류로 응답 |
| `PUT /api/photo-reports/{id}` | 보고서 저장, 적용한 초안 연결 | 작성자 · 관리자 | 403, 404, 422 |
| `POST /api/photo-reports/{id}/preview` | 저장하지 않고 PDF 미리보기 | 보고서 조회 권한 | 404, 422 |
| `POST /api/photo-reports/{id}/generate` | 문서 생성, 리비전 증가 | 작성자 · 관리자 | 403, 404, 422 필수값 |
| `GET /api/admin/rag/overview` · `compare` · `usage` | 판본, 조문 비교, 사용 집계 | 관리자 | 403 |
| `GET /api/retail/summary` · `monthly` · `customers/at-risk` | 매출 지표, 이탈 위험 고객 | 관리자 | 403, 503 분석 DB 없음 |
| `GET /health` | API와 DB 상태 | 없음 | 503 |

## 설계에서 지킨 선

1. **외부 LLM으로 나가는 지점은 코드 한 곳**입니다. 무엇이 나가는지 한 곳만 보면 됩니다.
2. **임베딩은 로컬에서** 계산합니다. 검색 단계에서는 데이터가 외부로 나가지 않습니다.
3. **API 컨테이너는 호스트 포트를 열지 않고** nginx를 통해서만 접근합니다.
4. **데이터 적재는 CLI에서만** 합니다. 화면의 관리 기능은 조회 전용입니다.
5. **분석 DB는 업무 DB와 분리**하고 읽기 전용 계정으로만 접속합니다.
6. **테이블 변경은 배포 단계에서 명시적으로**(Alembic) 적용합니다. 서버가 뜨면서 만들지 않습니다.
