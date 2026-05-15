#!/usr/bin/env python3
"""Build a strict SpeechBrain-style WER report from local token data."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from _edit_distance_compat import wer_details_by_utterance, wer_summary


def _alignment_signature(alignment_rows: list[tuple[str, int | None, int | None]]) -> str:
    return ",".join(row[0] for row in alignment_rows)


def build_report(input_path: Path) -> dict:
    payload = json.loads(input_path.read_text(encoding="utf-8"))
    references = payload["references"]
    hypotheses = payload["hypotheses"]

    details = wer_details_by_utterance(
        ref_dict=references,
        hyp_dict=hypotheses,
        compute_alignments=True,
        scoring_mode="all",
    )
    summary = wer_summary(details)
    detail_map = {item["key"]: item for item in details}

    return {
        "source_file": input_path.name,
        "scoring_mode": "all",
        "total_wer": summary["WER"],
        "sentence_error_rate": summary["SER"],
        "num_ref_sents": summary["num_ref_sents"],
        "num_absent_sents": summary["num_absent_sents"],
        "num_edits": summary["num_edits"],
        "insertions": summary["insertions"],
        "deletions": summary["deletions"],
        "substitutions": summary["substitutions"],
        "utt_b_hyp_absent": detail_map["utt_b"]["hyp_absent"],
        "utt_d_alignment_signature": _alignment_signature(detail_map["utt_d"]["alignment"]),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Build SpeechBrain WER report")
    parser.add_argument("--input", required=True, help="Input JSON path")
    parser.add_argument("--output", required=True, help="Output JSON path")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    report = build_report(input_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
