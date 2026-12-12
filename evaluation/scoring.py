
from collections import Counter, defaultdict


def evaluate_turn(row):
    failures = []

    if row.get("status") != "completed":
        return {
            "passed": False,
            "failed_checks": ["execution"],
        }

    expected = row["expected"]
    metrics = row.get("metrics", {})

    required_checks = ["source_accuracy"]

    if (
        expected.get("expected_context_terms")
        or expected.get("forbidden_context_terms")
    ):
        required_checks.append("contextual_accuracy")

    if expected.get("required_terms"):
        required_checks.append("keyword_coverage")

    if expected["expected_source"] in {
        "private_kb",
        "web_search",
    }:
        required_checks.append("citation_coverage")

    if not str(row.get("answer") or "").strip():
        failures.append("empty_answer")

    for check in required_checks:
        if metrics.get(check) != 1:
            failures.append(check)

    return {
        "passed": not failures,
        "failed_checks": failures,
    }


def summarize_results(results):
    categories = defaultdict(list)
    failure_counts = Counter()
    failed_turns = []

    for row in results:
        evaluation = evaluate_turn(row)

        row["strict_evaluation"] = evaluation

        categories[row["category"]].append(
            evaluation["passed"]
        )

        if not evaluation["passed"]:
            failure_counts.update(
                evaluation["failed_checks"]
            )

            failed_turns.append({
                "case_id": row["case_id"],
                "turn": row["turn"],
                "category": row["category"],
                "question": row["question"],
                "expected_source": (
                    row["expected"]["expected_source"]
                ),
                "actual_source": row.get("actual_source"),
                "failed_checks": evaluation["failed_checks"],
            })

    total = len(results)
    failed = len(failed_turns)
    passed = total - failed

    category_summary = {}

    for category, outcomes in categories.items():
        count = len(outcomes)
        category_passed = sum(outcomes)

        category_summary[category] = {
            "total": count,
            "passed": category_passed,
            "failed": count - category_passed,
            "pass_rate": round(
                category_passed / count * 100, 2
            ),
        }

    return {
        "total_turns": total,
        "passed_turns": passed,
        "failed_turns": failed,
        "pass_rate": round(
            passed / total * 100, 2
        ) if total else None,
        "category_summary": category_summary,
        "failure_counts": dict(failure_counts),
        "failed_cases": failed_turns,
    }
