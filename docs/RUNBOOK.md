# 운영 미니 런북

1. **기동과 헬스체크.** 프로젝트 루트에서 `uv run --project template-app uvicorn app.main:app --app-dir template-app`을 실행한다. `curl -fsS http://127.0.0.1:8000/health`로 확인한다.
2. **외부 지연·장애.** 일시 오류에서 재시도 후 `fallback`이 반환되는지 확인한다. 데모 전환 시 서버를 중지하고 같은 명령 앞에 `APP_MODE=mock`을 붙여 재기동한 후 샘플을 실행한다. 복구 확인 후 `APP_MODE=live`로 재기동한다.
3. **데이터·인덱스.** [저장소 및 버전 / 재구축 명령 / 재구축 후 건수와 샘플 조회 / 롤백 경로]. 기본 데모는 재구축할 인덱스가 없다.
4. **로그 추적.** 응답의 `X-Request-ID`로 서버 stdout/stderr에서 `pipeline_run`을 찾는다. 모드, `retrieval_ms`, `llm_ms`, `total_ms`, 마스킹 유형을 확인한다.
5. **장애 대응.** [ ] 헬스 실패 시 기동 로그와 포트 확인 [ ] 지연·폴백 증가 시 외부 호출과 타임아웃 확인 [ ] 413 증가 시 입력 크기 확인 [ ] 복구 후 정상·실패 샘플 재실행.
