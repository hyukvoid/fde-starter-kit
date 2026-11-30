import json
import os
from functools import lru_cache
from time import perf_counter, sleep
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field

from app.guard import mask_pii, validate_payload_size


class PipelineRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    text: str = Field(min_length=1)


class EvidenceItem(BaseModel):
    source: str
    excerpt: str


class PipelineMeta(BaseModel):
    request_id: str
    mode: Literal["live", "mock", "fallback"]
    retrieval_ms: float
    llm_ms: float
    total_ms: float
    input_tokens: int | None = None
    output_tokens: int | None = None
    estimated_cost_usd: float | None = None
    pii_masked: list[str]


class PipelineResponse(BaseModel):
    status: Literal["success", "warning"]
    answer: str
    evidence: list[EvidenceItem]
    latency_ms: float
    warning: str | None = None
    meta: PipelineMeta


def _retrieve(text: str) -> str:
    # 로컬 데모에서는 입력 원문만 근거로 사용한다.
    return "" if text == "[근거 없음]" else text


def _render_answer(evidence: str) -> str:
    return f"입력을 받았습니다. {evidence}"


def _generate_live(evidence: str) -> str:
    # 실제 연동 시 호출 자체에 타임아웃을 설정한다.
    return _render_answer(evidence)


@lru_cache(maxsize=128)
def _generate_cached(evidence: str, mode: str) -> str:
    return _generate(evidence, mode)


def _generate(evidence: str, mode: str) -> str:
    if mode == "mock":
        return _render_answer(evidence)
    for attempt in range(3):
        try:
            return _generate_live(evidence)
        except (TimeoutError, ConnectionError):
            if attempt == 2:
                raise
            sleep(0.05 * 2**attempt)
    raise AssertionError("retry loop exhausted")


def _elapsed(started: float) -> float:
    return round((perf_counter() - started) * 1000, 3)


def run_pipeline(request: PipelineRequest, request_id: str | None = None) -> PipelineResponse:
    started = perf_counter()
    validate_payload_size(len(request.text.encode("utf-8")))
    text, detected = mask_pii(request.text)
    mode = "mock" if os.getenv("APP_MODE") == "mock" else "live"

    stage_started = perf_counter()
    excerpt = _retrieve(text)
    retrieval_ms = _elapsed(stage_started)
    llm_ms = 0.0
    answer = ""
    warning = None
    if not excerpt:
        warning = "답변에 필요한 근거를 입력해 주세요."
    else:
        stage_started = perf_counter()
        try:
            generate = _generate_cached if len(excerpt) <= 4096 else _generate
            answer = generate(excerpt, mode)
        except (TimeoutError, ConnectionError):
            mode = "fallback"
            warning = "처리 서비스에 연결할 수 없습니다. 잠시 후 다시 시도해 주세요."
        llm_ms = _elapsed(stage_started)

    total_ms = _elapsed(started)
    meta = PipelineMeta(
        request_id=request_id or uuid4().hex,
        mode=mode,
        retrieval_ms=retrieval_ms,
        llm_ms=llm_ms,
        total_ms=total_ms,
        pii_masked=detected,
    )
    print(json.dumps({"event": "pipeline_run", **meta.model_dump()}), flush=True)
    return PipelineResponse(
        status="warning" if warning else "success",
        answer=answer,
        evidence=[EvidenceItem(source="요청 입력", excerpt=excerpt)] if excerpt else [],
        latency_ms=total_ms,
        warning=warning,
        meta=meta,
    )
