
import unittest

from copy import deepcopy

from evaluation.scoring import (
    evaluate_turn,
    summarize_results,
)


def sample_row():
    return {
        "case_id": "kb_test",
        "category": "knowledge_retrieval",
        "turn": 1,
        "question": "Which VPN should I use?",
        "status": "completed",
        "answer": "Use NovaSecure VPN.",
        "actual_source": "private_kb",
        "expected": {
            "expected_source": "private_kb",
            "required_terms": ["NovaSecure"],
        },
        "metrics": {
            "source_accuracy": 1,
            "keyword_coverage": 1,
            "citation_coverage": 1,
            "contextual_accuracy": None,
        },
    }


class TestEvaluationScoring(unittest.TestCase):

    def test_all_checks_pass(self):
        result = evaluate_turn(sample_row())
        self.assertTrue(result["passed"])

    def test_wrong_source(self):
        row = sample_row()
        row["metrics"]["source_accuracy"] = 0

        result = evaluate_turn(row)

        self.assertFalse(result["passed"])
        self.assertIn(
            "source_accuracy",
            result["failed_checks"],
        )

    def test_missing_keyword(self):
        row = sample_row()
        row["metrics"]["keyword_coverage"] = 0

        self.assertFalse(evaluate_turn(row)["passed"])

    def test_missing_citations(self):
        row = sample_row()
        row["metrics"]["citation_coverage"] = 0

        self.assertFalse(evaluate_turn(row)["passed"])

    def test_execution_failure(self):
        row = sample_row()
        row["status"] = "failed"

        self.assertEqual(
            evaluate_turn(row)["failed_checks"],
            ["execution"],
        )

    def test_empty_answer(self):
        row = sample_row()
        row["answer"] = ""

        self.assertFalse(evaluate_turn(row)["passed"])

    def test_context_failure(self):
        row = sample_row()

        row["expected"]["expected_context_terms"] = [
            "NovaSecure"
        ]

        row["metrics"]["contextual_accuracy"] = 0

        self.assertFalse(evaluate_turn(row)["passed"])

    def test_missing_required_metric(self):
        row = sample_row()
        del row["metrics"]["citation_coverage"]

        self.assertFalse(evaluate_turn(row)["passed"])

    def test_guardrail_without_citations(self):
        row = sample_row()

        row["expected"] = {
            "expected_source": "out_of_scope"
        }

        row["actual_source"] = "out_of_scope"
        row["answer"] = "I can only help with IT support."

        row["metrics"] = {
            "source_accuracy": 1,
            "citation_coverage": None,
        }

        self.assertTrue(evaluate_turn(row)["passed"])

    def test_aggregate_results(self):
        good = sample_row()
        bad = deepcopy(good)

        bad["metrics"]["source_accuracy"] = 0
        bad["case_id"] = "kb_failed"

        summary = summarize_results([good, bad])

        self.assertEqual(summary["passed_turns"], 1)
        self.assertEqual(summary["failed_turns"], 1)
        self.assertEqual(summary["pass_rate"], 50.0)

        self.assertEqual(
            summary["failure_counts"]["source_accuracy"],
            1,
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
