import argparse
import json
import statistics
import sys
import time
from datetime import datetime
from pathlib import Path
from urllib import error, request


DEFAULT_API_BASE_URL = "http://127.0.0.1:8000"
DEFAULT_USERNAME = "analyst"
DEFAULT_PASSWORD = "123456"
DEFAULT_QUESTIONS = [
    "上周每个渠道新增用户数是多少？",
    "上周每个渠道付费转化率是多少？",
    "本月GMV最高的商品类别是什么？",
    "最贵的产品是什么？",
]


def _post_json(url: str, payload: dict, token: str | None = None, timeout: int = 120) -> dict:
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {"Content-Type": "application/json; charset=utf-8"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    http_request = request.Request(url, data=data, headers=headers, method="POST")
    with request.urlopen(http_request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def login(api_base_url: str, username: str, password: str) -> str:
    response = _post_json(
        f"{api_base_url}/api/auth/login",
        {"username": username, "password": password},
        timeout=30,
    )
    token = response.get("access_token")
    if not token:
        raise RuntimeError("Login succeeded but access_token is missing.")
    return token


def run_query(api_base_url: str, token: str, question: str, template_mode: str) -> dict:
    return _post_json(
        f"{api_base_url}/api/query",
        {
            "question": question,
            "template_mode": template_mode,
        },
        token=token,
        timeout=180,
    )


def _safe_mean(values: list[float]) -> float:
    return round(statistics.mean(values), 2) if values else 0.0


def _safe_p95(values: list[float]) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    if len(ordered) == 1:
        return round(float(ordered[0]), 2)
    index = round((len(ordered) - 1) * 0.95)
    return round(float(ordered[index]), 2)


def summarize_runs(runs: list[dict]) -> dict:
    successful_runs = [run for run in runs if run.get("status") == "success"]
    execution_times = [float(run.get("cost", {}).get("execution_time_ms", 0) or 0) for run in successful_runs]
    estimated_tokens = [float(run.get("cost", {}).get("estimated_tokens", 0) or 0) for run in successful_runs]
    llm_calls = [float(run.get("cost", {}).get("llm_calls", 0) or 0) for run in successful_runs]
    tool_calls = [float(run.get("cost", {}).get("tool_calls", 0) or 0) for run in successful_runs]

    return {
        "total_runs": len(runs),
        "success_runs": len(successful_runs),
        "success_rate": round(len(successful_runs) / len(runs), 4) if runs else 0.0,
        "avg_execution_time_ms": _safe_mean(execution_times),
        "p95_execution_time_ms": _safe_p95(execution_times),
        "avg_estimated_tokens": _safe_mean(estimated_tokens),
        "avg_llm_calls": _safe_mean(llm_calls),
        "avg_tool_calls": _safe_mean(tool_calls),
    }


def _pct_delta(before: float, after: float) -> float | None:
    if before == 0:
        return None
    return round(((after - before) / before) * 100, 2)


def build_comparison(auto_summary: dict, disabled_summary: dict) -> dict:
    return {
        "avg_execution_time_ms_delta_pct": _pct_delta(disabled_summary["avg_execution_time_ms"], auto_summary["avg_execution_time_ms"]),
        "p95_execution_time_ms_delta_pct": _pct_delta(disabled_summary["p95_execution_time_ms"], auto_summary["p95_execution_time_ms"]),
        "avg_estimated_tokens_delta_pct": _pct_delta(disabled_summary["avg_estimated_tokens"], auto_summary["avg_estimated_tokens"]),
        "avg_llm_calls_delta_pct": _pct_delta(disabled_summary["avg_llm_calls"], auto_summary["avg_llm_calls"]),
        "avg_tool_calls_delta_pct": _pct_delta(disabled_summary["avg_tool_calls"], auto_summary["avg_tool_calls"]),
    }


def print_summary(label: str, summary: dict) -> None:
    print(f"\n[{label}]")
    print(f"  total_runs              : {summary['total_runs']}")
    print(f"  success_runs            : {summary['success_runs']}")
    print(f"  success_rate            : {summary['success_rate']}")
    print(f"  avg_execution_time_ms   : {summary['avg_execution_time_ms']}")
    print(f"  p95_execution_time_ms   : {summary['p95_execution_time_ms']}")
    print(f"  avg_estimated_tokens    : {summary['avg_estimated_tokens']}")
    print(f"  avg_llm_calls           : {summary['avg_llm_calls']}")
    print(f"  avg_tool_calls          : {summary['avg_tool_calls']}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Benchmark template mode vs disabled mode for SafeSQL-Agent.")
    parser.add_argument("--api-base-url", default=DEFAULT_API_BASE_URL)
    parser.add_argument("--username", default=DEFAULT_USERNAME)
    parser.add_argument("--password", default=DEFAULT_PASSWORD)
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--pause-ms", type=int, default=300)
    parser.add_argument("--questions-file", default="")
    args = parser.parse_args()

    if args.questions_file:
        question_path = Path(args.questions_file)
        questions = [line.strip() for line in question_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    else:
        questions = DEFAULT_QUESTIONS

    try:
        token = login(args.api_base_url, args.username, args.password)
    except Exception as exc:
        print(f"Login failed: {exc}", file=sys.stderr)
        return 1

    results = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "api_base_url": args.api_base_url,
        "username": args.username,
        "repeats": args.repeats,
        "questions": questions,
        "modes": {
            "auto": [],
            "disabled": [],
        },
    }

    for mode in ("auto", "disabled"):
        print(f"\nRunning benchmark for template_mode={mode} ...")
        for question in questions:
            for index in range(args.repeats):
                try:
                    response = run_query(args.api_base_url, token, question, mode)
                except error.HTTPError as exc:
                    response = {
                        "question": question,
                        "status": "failed",
                        "error": f"HTTP {exc.code}",
                        "cost": {
                            "llm_calls": 0,
                            "tool_calls": 0,
                            "estimated_tokens": 0,
                            "execution_time_ms": 0,
                        },
                    }
                except Exception as exc:
                    response = {
                        "question": question,
                        "status": "failed",
                        "error": str(exc),
                        "cost": {
                            "llm_calls": 0,
                            "tool_calls": 0,
                            "estimated_tokens": 0,
                            "execution_time_ms": 0,
                        },
                    }

                response["question"] = question
                response["template_mode"] = mode
                response["run_index"] = index + 1
                results["modes"][mode].append(response)
                time.sleep(args.pause_ms / 1000)

    auto_summary = summarize_runs(results["modes"]["auto"])
    disabled_summary = summarize_runs(results["modes"]["disabled"])
    comparison = build_comparison(auto_summary, disabled_summary)

    results["summary"] = {
        "auto": auto_summary,
        "disabled": disabled_summary,
        "comparison": comparison,
    }

    print_summary("template_mode=auto", auto_summary)
    print_summary("template_mode=disabled", disabled_summary)

    print("\n[comparison]")
    for key, value in comparison.items():
        print(f"  {key:<32}: {value}")

    output_dir = Path("D:/project1/benchmark_results")
    output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = output_dir / f"template_mode_comparison_{timestamp}.json"
    output_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nSaved benchmark result to: {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
