import argparse
import json
import math
import sys
from contextlib import redirect_stdout
from pathlib import Path
from time import perf_counter


def fraction(matches: int, count: int) -> str:
    if not count:
        return "[미측정]"
    return f"{matches}/{count} ({matches / count:.1%})"


def percentile(values: list[float], quantile: float) -> float:
    return sorted(values)[math.ceil(len(values) * quantile) - 1]


def main() -> int:
    path = Path(__file__).resolve()
    parser = argparse.ArgumentParser(description="로컬 파이프라인 골든 셋 평가")
    parser.add_argument("--dataset", type=Path, default=path.with_name("eval_dataset.jsonl"))
    args = parser.parse_args()

    sys.path.insert(0, str(path.parent.parent / "template-app"))
    from app.pipeline import PipelineRequest, run_pipeline

    rows = [
        json.loads(line)
        for line in args.dataset.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if not rows:
        parser.error("골든 셋에 평가할 입력이 없습니다.")

    latencies = []
    costs = []
    status_matches = citation_count = citations = abstention_matches = 0
    failures = []
    for row in rows:
        started = perf_counter()
        with redirect_stdout(sys.stderr):
            result = run_pipeline(PipelineRequest(text=row["text"]))
        latencies.append((perf_counter() - started) * 1000)
        meta = result.meta
        costs.append(meta.estimated_cost_usd)
        status_match = result.status == row["expected_status"]
        cited = any(item.source.strip() and item.excerpt.strip() for item in result.evidence)
        abstained = bool(
            result.warning and not result.answer.strip() and meta.mode != "fallback"
        )
        abstention_match = abstained == row["expect_abstention"]
        status_matches += status_match
        citation_count += row["expect_citation"]
        citations += cited and row["expect_citation"]
        abstention_matches += abstention_match
        pii_match = set(meta.pii_masked) == set(row.get("expected_pii", []))
        if not (status_match and cited == row["expect_citation"] and abstention_match and pii_match):
            failures.append(row["id"])

    count = len(rows)
    total_cost = "[미측정]"
    if all(cost is not None for cost in costs):
        total_cost = f"{sum(cost for cost in costs if cost is not None):.6f}"
    metrics = [
        ("총 건수", count),
        ("기대 상태 일치율", fraction(status_matches, count)),
        ("출처 인용률 (인용 기대 건)", fraction(citations, citation_count)),
        ("거절·보류 정확도 (전체 건)", fraction(abstention_matches, count)),
        ("지연시간 p50 (ms)", f"{percentile(latencies, 0.50):.3f}"),
        ("지연시간 p95 (ms)", f"{percentile(latencies, 0.95):.3f}"),
        ("총 비용 (USD)", total_cost),
    ]
    print("| 지표 | 결과 |")
    print("|---|---:|")
    for name, value in metrics:
        print(f"| {name} | {value} |")
    if failures:
        print(f"기대 결과 불일치 ID — {', '.join(failures)}", file=sys.stderr)
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
