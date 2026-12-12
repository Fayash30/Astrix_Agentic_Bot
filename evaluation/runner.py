
import argparse
import json
import math

from datetime import datetime, timezone
from pathlib import Path
from statistics import mean, median
from time import perf_counter
from evaluation.scoring import summarize_results
from uuid import uuid4


BASE_DIR = Path(__file__).resolve().parent
DATASET_PATH = BASE_DIR / "dataset.json"
REPORTS_DIR = BASE_DIR / "reports"


def parse_args():
    parser = argparse.ArgumentParser(
        description="Astrix Evaluation Framework"
    )

    parser.add_argument(
        "--no-judge",
        action="store_true",
        help="Skip LLM-based semantic evaluation"
    )

    parser.add_argument(
        "--category",
        nargs="+",
        help="Evaluate selected categories"
    )

    parser.add_argument(
        "--case",
        nargs="+",
        help="Evaluate selected case IDs"
    )

    parser.add_argument(
        "--list",
        action="store_true",
        help="List test cases without executing them"
    )

    return parser.parse_args()


def aggregate_metric(results, metric):
    values = [
        row["metrics"][metric]
        for row in results
        if row.get("metrics", {}).get(metric) is not None
    ]

    return {
        "score": (
            round(mean(values) * 100, 2)
            if values else None
        ),
        "evaluated_turns": len(values)
    }


def sanitize_citations(citations):
    sanitized = []

    for citation in citations:
        item = dict(citation)

        if item.get("type") == "private_kb":
            title = item.get("title", "")

            item["title"] = (
                title.replace("\\", "/").split("/")[-1]
            )

        sanitized.append(item)

    return sanitized


def list_cases(dataset):
    print("\n" + "=" * 70)
    print("AVAILABLE EVALUATION CASES")
    print("=" * 70)

    for case in dataset:
        print(
            f"{case['id']:15} | "
            f"{case['category']:25} | "
            f"{len(case['turns'])} turn(s)"
        )

    print("\nTotal scenarios:", len(dataset))
    print(
        "Total turns:",
        sum(len(case["turns"]) for case in dataset)
    )
    print("No API calls were made.")


def main():
    args = parse_args()

    dataset = json.loads(
        DATASET_PATH.read_text(encoding="utf-8")
    )

    # Listing cases does not initialize Astrix.
    if args.list:
        list_cases(dataset)
        return

    # Validate requested case IDs.
    available_ids = {
        case["id"] for case in dataset
    }

    if args.case:
        unknown = set(args.case) - available_ids

        if unknown:
            raise SystemExit(
                f"Unknown case IDs: {sorted(unknown)}"
            )

    # Filter by category.
    if args.category:
        dataset = [
            case for case in dataset
            if case["category"] in args.category
        ]

    # Filter by case ID.
    if args.case:
        dataset = [
            case for case in dataset
            if case["id"] in args.case
        ]

    if not dataset:
        raise SystemExit(
            "No matching evaluation cases found."
        )

    # Import the application only when executing tests.
    from app.rag.workflow import ask, llm

    from evaluation.metrics import (
        JudgeResult,
        deterministic_metrics,
        semantic_metrics,
        extract_evidence,
    )

    REPORTS_DIR.mkdir(exist_ok=True)

    judge = None

    if not args.no_judge:
        judge = llm().with_structured_output(
            JudgeResult,
            method="json_mode"
        )

    results = []

    total_turns = sum(
        len(case["turns"]) for case in dataset
    )

    judge_eligible_turns = sum(
        bool(turn.get("reference_answer"))
        for case in dataset
        for turn in case["turns"]
    )

    print("\n" + "=" * 70)
    print("ASTRIX EVALUATION FRAMEWORK")
    print("=" * 70)
    print("Scenarios:", len(dataset))
    print("Total turns:", total_turns)
    print(
        "LLM Judge:",
        "DISABLED" if args.no_judge else "ENABLED"
    )
    print(
        "Planned judge evaluations:",
        0 if args.no_judge else judge_eligible_turns
    )
    print("=" * 70)

    completed = 0
    benchmark_start = perf_counter()

    for case in dataset:

        # Isolate each scenario while preserving
        # memory between turns within that scenario.
        thread_id = str(uuid4())

        for turn_number, expected in enumerate(
            case["turns"], start=1
        ):
            completed += 1

            question = expected["question"]

            print("\n" + "=" * 70)
            print(
                f"[{completed}/{total_turns}] "
                f"{case['id']} | Turn {turn_number}"
            )
            print("Question:", question)

            row = {
                "case_id": case["id"],
                "category": case["category"],
                "turn": turn_number,
                "question": question,
                "expected": expected,
                "metrics": {},
                "status": "failed",
                "judge_status": "not_applicable"
            }

            start = perf_counter()

            try:
                result = ask(
                    question,
                    conversation_id=thread_id
                )

                row["latency_seconds"] = round(
                    perf_counter() - start, 3
                )

                row["status"] = "completed"

                row["actual_source"] = result["source_used"]
                row["answer"] = result["answer"]

                row["contextualized_question"] = result.get(
                    "contextualized_question",
                    question
                )

                row["trace"] = result.get("trace", [])

                row["citations"] = sanitize_citations(
                    result.get("citations", [])
                )

                # Preserve evidence for manual evaluation.
                row["retrieved_evidence"] = extract_evidence(
                    result
                )

                # Deterministic evaluation.
                row["metrics"] = deterministic_metrics(
                    result,
                    expected
                )

                # Optional semantic evaluation.
                if expected.get("reference_answer"):

                    if judge is None:
                        row["judge_status"] = "skipped"

                    else:
                        judge_start = perf_counter()

                        try:
                            semantic = semantic_metrics(
                                result,
                                expected,
                                judge
                            )

                            if semantic is not None:
                                row["metrics"].update({
                                    "correctness":
                                        semantic["correctness"],

                                    "faithfulness":
                                        semantic["faithfulness"],

                                    "retrieval_relevance":
                                        semantic["retrieval_relevance"]
                                })

                                row["judge_reasoning"] = (
                                    semantic["reasoning"]
                                )

                                row["judge_status"] = "completed"

                        except Exception as error:
                            row["judge_error"] = str(error)
                            row["judge_status"] = "failed"

                        finally:
                            row["judge_latency_seconds"] = round(
                                perf_counter() - judge_start,
                                3
                            )

                print(
                    "Expected source:",
                    expected["expected_source"]
                )

                print(
                    "Actual source:",
                    row["actual_source"]
                )

                print(
                    "Source match:",
                    "PASS"
                    if row["metrics"]["source_accuracy"]
                    else "FAIL"
                )

                print(
                    "Latency:",
                    row["latency_seconds"],
                    "s"
                )

                print("Metrics:", row["metrics"])

                if row["judge_status"] == "failed":
                    print(
                        "Judge failed:",
                        row["judge_error"]
                    )

            except Exception as error:
                row["status"] = "failed"
                row["error"] = str(error)

                row["latency_seconds"] = round(
                    perf_counter() - start, 3
                )

                print("EXECUTION FAILED:", error)

            results.append(row)

    # Aggregate results.
    strict_summary = summarize_results(results)

    successful = [
        row for row in results
        if row["status"] == "completed"
    ]

    latencies = sorted(
        row["latency_seconds"]
        for row in successful
    )

    metric_names = [
        "source_accuracy",
        "contextual_accuracy",
        "keyword_coverage",
        "citation_coverage",
        "correctness",
        "faithfulness",
        "retrieval_relevance"
    ]

    summary = {
        metric: aggregate_metric(results, metric)
        for metric in metric_names
    }

    summary["execution_reliability"] = {
        "score": round(
            len(successful) / total_turns * 100, 2
        ),
        "evaluated_turns": total_turns
    }

    # End-to-end source success counts execution
    # failures as unsuccessful, unlike conditional
    # source accuracy.
    source_passes = sum(
        row["status"] == "completed"
        and row.get("metrics", {}).get("source_accuracy") == 1
        for row in results
    )

    summary["end_to_end_source_success"] = {
        "score": round(
            source_passes / total_turns * 100, 2
        ),
        "evaluated_turns": total_turns
    }

    summary["latency"] = {
        "mean_seconds": (
            round(mean(latencies), 3)
            if latencies else None
        ),

        "median_seconds": (
            round(median(latencies), 3)
            if latencies else None
        ),

        "p95_seconds": (
            latencies[
                math.ceil(len(latencies) * 0.95) - 1
            ]
            if latencies else None
        )
    }

    judge_completed = sum(
        row["judge_status"] == "completed"
        for row in results
    )

    judge_errors = sum(
        row["judge_status"] == "failed"
        for row in results
    )

    timestamp = datetime.now(timezone.utc)

    report = {
        "timestamp": timestamp.isoformat(),

        "evaluation_mode": (
            "deterministic"
            if args.no_judge else "full"
        ),

        "judge_enabled": not args.no_judge,

        "filters": {
            "categories": args.category,
            "case_ids": args.case
        },

        "scenarios": len(dataset),
        "total_turns": total_turns,
        "successful_turns": len(successful),
        "failed_turns": total_turns - len(successful),

        "judge_eligible_turns": judge_eligible_turns,
        "judge_completed": judge_completed,
        "judge_errors": judge_errors,

        "total_runtime_seconds": round(
            perf_counter() - benchmark_start, 3
        ),

        "summary": summary,
        "strict_evaluation": strict_summary,
        "results": results
    }

    mode = (
        "deterministic"
        if args.no_judge else "full"
    )

    report_path = REPORTS_DIR / (
        f"report_{timestamp:%Y%m%d_%H%M%S}_{mode}.json"
    )

    report_path.write_text(
        json.dumps(
            report,
            indent=2,
            ensure_ascii=False,
            default=str
        ),
        encoding="utf-8"
    )

    print("\n" + "=" * 70)
    print("ASTRIX EVALUATION REPORT")
    print("=" * 70)

    print("Mode:", mode.upper())
    print("Successful turns:", len(successful))
    print("Failed turns:", total_turns - len(successful))
    print("Judge evaluations:", judge_completed)
    print("Judge errors:", judge_errors)

    print("\nMETRIC SUMMARY")
    print("-" * 70)

    for metric, value in summary.items():

        if metric == "latency":
            print(f"{metric}: {value}")
            continue

        score = value["score"]
        count = value["evaluated_turns"]

        if score is None:
            print(f"{metric}: N/A")
        else:
            print(
                f"{metric}: {score:.2f}% "
                f"({count} evaluated turns)"
            )

    print(
        "\nTotal runtime:",
        report["total_runtime_seconds"],
        "seconds"
    )
    print("\nSTRICT DETERMINISTIC EVALUATION")
    print("-" * 70)

    print(
        f"Passed: {strict_summary['passed_turns']}"
        f"/{strict_summary['total_turns']}"
    )

    print(
        f"Pass rate: {strict_summary['pass_rate']:.2f}%"
    )

    print("\nCATEGORY-WISE RESULTS")
    print("-" * 70)

    for category, stats in (
        strict_summary["category_summary"].items()
    ):
        print(
            f"{category:25} | "
            f"{stats['passed']}/{stats['total']} | "
            f"{stats['pass_rate']:.2f}%"
        )

    print("\nFAILURE BREAKDOWN")
    print("-" * 70)

    if strict_summary["failure_counts"]:
        for check, count in (
            strict_summary["failure_counts"].items()
        ):
            print(f"{check}: {count}")
    else:
        print("No failed checks.")
    print("\nReport saved:", report_path)


if __name__ == "__main__":
    main()
