
import json
from pathlib import Path
from collections import defaultdict

from src.detection.rule_engine import detect_findings
from src.models.schemas import TranscriptTurn


ROOT = Path(__file__).resolve().parents[1]
DATASET_PATH = ROOT / "data" / "evaluation_cases.json"


def load_dataset():
    with DATASET_PATH.open("r", encoding="utf-8") as file:
        return json.load(file)


def calculate_metrics(tp, fp, fn):
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0

    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall
        else 0.0
    )

    return precision, recall, f1


def main():
    dataset = load_dataset()

    totals = defaultdict(lambda: {"tp": 0, "fp": 0, "fn": 0})
    all_rule_ids = set()

    print("\n========== VOXGUARD DETECTION EVALUATION ==========\n")

    for case in dataset:
        transcript = [
            TranscriptTurn(**turn)
            for turn in case["transcript"]
        ]

        expected = set(case["expected_rules"])

        findings = detect_findings(transcript)

        predicted = {
            finding.rule_id
            for finding in findings
        }

        all_rule_ids.update(expected)
        all_rule_ids.update(predicted)

        true_positive = expected & predicted
        false_positive = predicted - expected
        false_negative = expected - predicted

        for rule_id in true_positive:
            totals[rule_id]["tp"] += 1

        for rule_id in false_positive:
            totals[rule_id]["fp"] += 1

        for rule_id in false_negative:
            totals[rule_id]["fn"] += 1

        status = "PASS" if not false_positive and not false_negative else "CHECK"

        print(f"{case['case_id']} | {status} | {case['description']}")

        if false_positive:
            print(f"  Unexpected findings: {sorted(false_positive)}")

        if false_negative:
            print(f"  Missed findings: {sorted(false_negative)}")

    print("\n---------------- PER-RULE METRICS ----------------")

    total_tp = 0
    total_fp = 0
    total_fn = 0

    for rule_id in sorted(all_rule_ids):
        values = totals[rule_id]

        tp = values["tp"]
        fp = values["fp"]
        fn = values["fn"]

        precision, recall, f1 = calculate_metrics(tp, fp, fn)

        total_tp += tp
        total_fp += fp
        total_fn += fn

        print(f"\nRule: {rule_id}")
        print(f"  TP: {tp} | FP: {fp} | FN: {fn}")
        print(f"  Precision: {precision:.3f}")
        print(f"  Recall:    {recall:.3f}")
        print(f"  F1 score:  {f1:.3f}")

    precision, recall, f1 = calculate_metrics(
        total_tp,
        total_fp,
        total_fn,
    )

    print("\n---------------- MICRO-AVERALL ----------------")
    print(f"True positives:  {total_tp}")
    print(f"False positives: {total_fp}")
    print(f"False negatives: {total_fn}")
    print(f"Micro precision: {precision:.3f}")
    print(f"Micro recall:    {recall:.3f}")
    print(f"Micro F1 score:  {f1:.3f}")

    print("\n==================================================")

    if total_fp == 0 and total_fn == 0:
        print("All labelled evaluation cases matched expected rules.")
    else:
        print("Some cases need investigation. Review CHECK cases above.")


if __name__ == "__main__":
    main()
