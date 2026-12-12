
import json
from pathlib import Path
from statistics import mean


REPORT_DIR = Path(__file__).resolve().parent / "reports"

# Manually labeled relevant evidence.
REMOTE = "2f2887f50f9b6fba6d660e5bbf418f26053ba34315ceba9e89a2e287234fbb65"

HANDBOOK_1 = "ed066446d421cee48096369bb86cd036082777f33d40f0eda579eb087cb26a51"

HANDBOOK_2 = "38f49738eb35be9995d0abcc46ef00f5e1f22a712f6d02f01a1a4a32bbe609a6"

RUNBOOK = "a6020d386b3d55603c7c54ee20421d16de64b57eab3ff890f251eb72e37dae9f"


GROUND_TRUTH = {
    "kb_001": {REMOTE, HANDBOOK_1},
    "kb_002": {HANDBOOK_1},
    "kb_003": {HANDBOOK_1},
    "kb_004": {HANDBOOK_1},
    "kb_005": {REMOTE},
    "kb_006": {REMOTE},
    "kb_007": {REMOTE},
    "kb_008": {REMOTE},
    "kb_009": {HANDBOOK_2},
    "kb_010": {HANDBOOK_2},
    "kb_011": {HANDBOOK_2},
    "kb_012": {HANDBOOK_2},
    "kb_013": {RUNBOOK},
    "kb_014": {RUNBOOK},
    "kb_015": {RUNBOOK},
}


def calculate_metrics(retrieved, relevant, k=4):

    ranked = retrieved[:k]
    matches = set(ranked) & relevant

    first_relevant_rank = next(
        (
            rank
            for rank, chunk_id in enumerate(ranked, 1)
            if chunk_id in relevant
        ),
        None,
    )

    return {
        "hit_at_1": float(
            bool(ranked and ranked[0] in relevant)
        ),
        "hit_at_k": float(bool(matches)),
        "recall_at_k": len(matches) / len(relevant),
        "precision_at_k": len(matches) / k,
        "reciprocal_rank": (
            1 / first_relevant_rank
            if first_relevant_rank
            else 0.0
        ),
    }


def main():

    inspection = json.loads(
        (REPORT_DIR / "retrieval_inspection.json")
        .read_text(encoding="utf-8")
    )

    k = inspection["top_k"]
    results = []
    seen = set()

    for result in inspection["results"]:

        case_id = result["case_id"]

        if case_id in seen:
            raise ValueError(f"Duplicate case: {case_id}")

        seen.add(case_id)

        relevant = GROUND_TRUTH[case_id]

        retrieved = [
            chunk["chunk_id"]
            for chunk in result.get("retrieved_chunks", [])
        ]

        metrics = calculate_metrics(
            retrieved, relevant, k
        )

        results.append({
            "case_id": case_id,
            "question": result["question"],
            "status": result["status"],
            "metrics": metrics,
        })

    if seen != set(GROUND_TRUTH):
        raise ValueError("Incomplete evaluation dataset")

    summary = {
        metric: mean(
            result["metrics"][metric]
            for result in results
        )
        for metric in results[0]["metrics"]
    }

    report = {
        "total_queries": len(results),
        "top_k": k,
        "unique_observed_chunks": (
            inspection["unique_retrieved_chunks"]
        ),
        "summary": summary,
        "limitations": [
            "Small simulated enterprise knowledge base.",
            "Relevance labels cover the observed chunks.",
            "Recall@4 has limited discriminative value.",
            "Retrieval metrics do not measure answer quality.",
        ],
        "results": results,
    }

    output = REPORT_DIR / "retrieval_metrics.json"

    output.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print("\n" + "=" * 60)
    print("ASTRIX RETRIEVAL BENCHMARK")
    print("=" * 60)

    print(f"Total queries: {len(results)}")
    print(f"Hit@1: {summary['hit_at_1']:.2%}")
    print(f"Hit@{k}: {summary['hit_at_k']:.2%}")
    print(f"Recall@{k}: {summary['recall_at_k']:.2%}")
    print(f"Precision@{k}: {summary['precision_at_k']:.2%}")
    print(f"MRR@{k}: {summary['reciprocal_rank']:.4f}")

    print(f"\nReport saved: {output}")
    print("No external API calls were made.")


if __name__ == "__main__":
    main()
