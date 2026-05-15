#!/usr/bin/env python3
"""Minimal SpeechBrain edit-distance compatibility layer."""

from __future__ import annotations

import collections
from typing import Callable


EDIT_SYMBOLS = {
    "eq": "=",
    "ins": "I",
    "del": "D",
    "sub": "S",
}


def _str_equals(a: str, b: str) -> bool:
    return a == b


def op_table(a, b, equality_comparator: Callable[[str, str], bool] = _str_equals):
    prev_row = [j for j in range(len(b) + 1)]
    curr_row = [0] * (len(b) + 1)
    table = [
        [EDIT_SYMBOLS["eq"] for _ in range(len(b) + 1)]
        for _ in range(len(a) + 1)
    ]
    for i in range(len(a) + 1):
        table[i][0] = EDIT_SYMBOLS["del"]
    for j in range(len(b) + 1):
        table[0][j] = EDIT_SYMBOLS["ins"]
    table[0][0] = EDIT_SYMBOLS["eq"]

    for i, a_token in enumerate(a, start=1):
        curr_row[0] += 1
        for j, b_token in enumerate(b, start=1):
            insertion_cost = curr_row[j - 1] + 1
            deletion_cost = prev_row[j] + 1
            substitution = 0 if equality_comparator(a_token, b_token) else 1
            substitution_cost = prev_row[j - 1] + substitution

            if substitution_cost < insertion_cost and substitution_cost < deletion_cost:
                curr_row[j] = substitution_cost
                if substitution:
                    table[i][j] = EDIT_SYMBOLS["sub"]
            elif deletion_cost < insertion_cost:
                curr_row[j] = deletion_cost
                table[i][j] = EDIT_SYMBOLS["del"]
            else:
                curr_row[j] = insertion_cost
                table[i][j] = EDIT_SYMBOLS["ins"]
        prev_row[:] = curr_row[:]
    return table


def alignment(table):
    result = []
    i = len(table) - 1
    j = len(table[0]) - 1
    while not (i == 0 and j == 0):
        if i == 0:
            j -= 1
            result.insert(0, (EDIT_SYMBOLS["ins"], None, j))
        elif j == 0:
            i -= 1
            result.insert(0, (EDIT_SYMBOLS["del"], i, None))
        else:
            if table[i][j] == EDIT_SYMBOLS["ins"]:
                j -= 1
                result.insert(0, (EDIT_SYMBOLS["ins"], None, j))
            elif table[i][j] == EDIT_SYMBOLS["del"]:
                i -= 1
                result.insert(0, (EDIT_SYMBOLS["del"], i, None))
            elif table[i][j] == EDIT_SYMBOLS["sub"]:
                i -= 1
                j -= 1
                result.insert(0, (EDIT_SYMBOLS["sub"], i, j))
            else:
                i -= 1
                j -= 1
                result.insert(0, (EDIT_SYMBOLS["eq"], i, j))
    return result


def count_ops(table):
    edits = collections.Counter()
    i = len(table) - 1
    j = len(table[0]) - 1
    while not (i == 0 and j == 0):
        if i == 0:
            edits["insertions"] += 1
            j -= 1
        elif j == 0:
            edits["deletions"] += 1
            i -= 1
        else:
            if table[i][j] == EDIT_SYMBOLS["ins"]:
                edits["insertions"] += 1
                j -= 1
            elif table[i][j] == EDIT_SYMBOLS["del"]:
                edits["deletions"] += 1
                i -= 1
            else:
                if table[i][j] == EDIT_SYMBOLS["sub"]:
                    edits["substitutions"] += 1
                i -= 1
                j -= 1
    return edits


def wer_details_by_utterance(
    ref_dict,
    hyp_dict,
    compute_alignments=False,
    scoring_mode="strict",
    equality_comparator: Callable[[str, str], bool] = _str_equals,
):
    details_by_utterance = []
    for key, ref_tokens in ref_dict.items():
        utterance_details = {
            "key": key,
            "scored": False,
            "hyp_absent": None,
            "hyp_empty": None,
            "num_edits": None,
            "num_ref_tokens": len(ref_tokens),
            "WER": None,
            "insertions": None,
            "deletions": None,
            "substitutions": None,
            "alignment": None,
            "ref_tokens": ref_tokens if compute_alignments else None,
            "hyp_tokens": None,
        }
        if key in hyp_dict:
            utterance_details.update({"hyp_absent": False})
            hyp_tokens = hyp_dict[key]
        elif scoring_mode == "all":
            utterance_details.update({"hyp_absent": True})
            hyp_tokens = []
        elif scoring_mode == "present":
            utterance_details.update({"hyp_absent": True})
            details_by_utterance.append(utterance_details)
            continue
        elif scoring_mode == "strict":
            raise KeyError(f"Key {key} in reference but missing in hypothesis and strict mode on.")
        else:
            raise ValueError(f"Invalid scoring mode: {scoring_mode}")

        table = op_table(ref_tokens, hyp_tokens, equality_comparator=equality_comparator)
        ops = count_ops(table)
        if len(ref_tokens) == 0 or ref_tokens[0] == "":
            num_ref_tokens = 0
        else:
            num_ref_tokens = len(ref_tokens)

        utterance_details.update(
            {
                "scored": True,
                "hyp_empty": True if len(hyp_tokens) == 0 else False,
                "num_edits": sum(ops.values()),
                "num_ref_tokens": num_ref_tokens,
                "WER": 100.0 * sum(ops.values()) / max(1, num_ref_tokens),
                "insertions": ops["insertions"],
                "deletions": ops["deletions"],
                "substitutions": ops["substitutions"],
                "alignment": alignment(table) if compute_alignments else None,
                "ref_tokens": ref_tokens if compute_alignments else None,
                "hyp_tokens": hyp_tokens if compute_alignments else None,
            }
        )
        details_by_utterance.append(utterance_details)
    return details_by_utterance


def wer_summary(details_by_utterance):
    ins = dels = subs = 0
    num_scored_tokens = num_scored_sents = num_edits = num_erroneous_sents = num_absent_sents = num_ref_sents = 0
    for dets in details_by_utterance:
        num_ref_sents += 1
        if dets["scored"]:
            num_scored_sents += 1
            num_scored_tokens += dets["num_ref_tokens"]
            ins += dets["insertions"]
            dels += dets["deletions"]
            subs += dets["substitutions"]
            num_edits += dets["num_edits"]
            if dets["num_edits"] > 0:
                num_erroneous_sents += 1
        if dets["hyp_absent"]:
            num_absent_sents += 1
    wer = 100.0 * num_edits / num_scored_tokens if num_scored_tokens != 0 else 0.0
    return {
        "WER": wer,
        "SER": 100.0 * num_erroneous_sents / num_scored_sents,
        "num_edits": num_edits,
        "num_scored_tokens": num_scored_tokens,
        "num_erroneous_sents": num_erroneous_sents,
        "num_scored_sents": num_scored_sents,
        "num_absent_sents": num_absent_sents,
        "num_ref_sents": num_ref_sents,
        "insertions": ins,
        "deletions": dels,
        "substitutions": subs,
    }
