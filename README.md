# FDE 실전 스타터 킷

4시간 AI 활용 과제를 위한 FastAPI 데모와 한국어 제출 템플릿이다.

## 실행

저장소 루트에서 아래 명령 하나로 의존성을 설치하고 서버를 시작한다.

```bash
uv run --project template-app uvicorn app.main:app --app-dir template-app
```

브라우저에서 http://127.0.0.1:8000 을 연다. 기본 실행에 필요한 환경변수는 없다. 주소나 포트가 필요하면 `UVICORN_HOST`, `UVICORN_PORT`를 지정한다. 과제에서 추가하는 변수는 이름, 필수 여부, 기본값, 용도를 여기에 기록한다. 비밀 값은 커밋하지 않는다.

`APP_MODE=live`가 기본이며 현재 생성기는 로컬 예시다. 실행 명령 앞에 `APP_MODE=mock`을 붙이면 연동 지점을 우회하는 고정 데모 모드로 실행한다. 일시 오류는 최대 세 번 시도하며 끝까지 실패하면 `fallback` 경고를 반환한다. 로그 추적과 전환 절차는 [운영 런북](docs/RUNBOOK.md)을 따른다.

| 메서드와 경로 | 용도 |
|---|---|
| GET / | 데모 화면 |
| GET /health | 서버 생존 확인 |
| POST /api/run | JSON 입력 `{"text":"샘플"}` 처리. 본문 5 MiB 초과는 413, 잘못된 입력은 422, 예상하지 못한 서버 오류는 500. 추적용 `X-Request-ID`를 반환한다. |
| GET /docs | API 명세와 요청 실습 |

## 착수와 시연

1. 고객의 사용자, 결정 지점, 성공 기준을 입력 예시 하나와 함께 [설계 결정](docs/DECISIONS.md)에 적는다.
2. `app/pipeline.py`의 더미 로직과 화면의 샘플을 고객 시나리오로 교체한다.
3. 정상 샘플 두 개로 결과, 근거, 처리 시간을 보여준다. 실패 샘플로 오류 안내를 시연한다.
4. 검증 결과와 AI 사용 판단을 기록하고 [발표 순서](docs/DEMO_PITCH.md)에 맞춰 리허설한다.

```bash
./scripts/check_env.sh
cd template-app
uv sync
uv run ruff check .
uv run pytest
```

## 디렉터리

프로젝트 루트에서 `uv run --project template-app python scripts/eval.py`로 샘플 5건을 평가한다. `--dataset 경로`로 골든 셋을 바꿀 수 있다. 지연시간은 로컬 파이프라인 호출의 nearest-rank 백분위이며, 기본 셋의 `[근거 없음]`은 보류 분기를 확인하는 합성 입력이다. 마스킹은 등록된 패턴에 한정된다.

- `CLAUDE.md` — 과제 당일 AI 작업 규칙
- `docs/` — 설계·검증, AI 활용 기록, 고객 발표
- `scripts/` — 환경 점검
- `template-app/app/` — API, 처리 함수, 단일 HTML 화면
- `template-app/tests/` — 스모크 테스트
