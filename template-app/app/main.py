import json
import logging
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from starlette.concurrency import run_in_threadpool

from app.guard import validate_payload_size
from app.pipeline import PipelineRequest, PipelineResponse, run_pipeline

app = FastAPI(title="FDE 데모")
logger = logging.getLogger(__name__)


@app.exception_handler(Exception)
async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    request_id = getattr(request.state, "request_id", uuid4().hex)
    logger.error("request_id=%s error_type=%s", request_id, type(exc).__name__)
    return JSONResponse(
        status_code=500,
        content={"detail": "서버 오류가 발생했습니다. 잠시 후 다시 시도해 주세요."},
        headers={"X-Request-ID": request_id},
    )


@app.get("/", response_class=FileResponse)
def index() -> FileResponse:
    return FileResponse(Path(__file__).parent / "static" / "index.html")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post(
    "/api/run",
    responses={413: {"description": "입력 크기 초과"}, 422: {"description": "잘못된 입력"}},
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {"application/json": {"schema": PipelineRequest.model_json_schema()}},
        },
    },
)
async def run(request: Request, response: Response) -> PipelineResponse:
    request_id = uuid4().hex
    request.state.request_id = request_id
    headers = {"X-Request-ID": request_id}

    body = bytearray()
    try:
        async for chunk in request.stream():
            validate_payload_size(len(body) + len(chunk))
            body.extend(chunk)
    except ValueError as exc:
        raise HTTPException(413, str(exc), headers=headers) from None

    try:
        payload = PipelineRequest.model_validate(json.loads(body))
        validate_payload_size(len(payload.text.encode("utf-8")))
    except (ValueError, RecursionError):
        raise HTTPException(422, "처리할 텍스트를 확인해 주세요.", headers=headers) from None

    response.headers.update(headers)
    return await run_in_threadpool(run_pipeline, payload, request_id)
