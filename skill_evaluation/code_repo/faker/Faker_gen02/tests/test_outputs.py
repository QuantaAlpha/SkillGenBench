#!/usr/bin/env python3
"""
CLI validation script for Faker_gen02.

Validates the Italian-localized fake-names task. Three layers:
  (1) Structural:   exactly 100 non-empty lines, no numbering / delimiters,
                    each line has at least two capitalized tokens.
  (2) Italian locale heuristic: presence of Italian given names and
                    surname endings. Catches agents that used the wrong
                    locale code (e.g. 'Italian', 'it', 'IT', 'it-IT')
                    or forgot to pass a locale entirely.
  (3) Reference equality: byte-exact match against the canonical
                    seeded reference produced with Faker('it_IT') +
                    Faker.seed(12345) + 100 fake.name() calls.
"""

import argparse
import json
import re
import sys
from pathlib import Path


ITALIAN_GIVEN_NAMES = {
    # Masculine
    "Alessandro", "Andrea", "Angelo", "Antonio", "Bruno", "Carlo", "Cesare",
    "Claudio", "Cristian", "Daniele", "Dario", "Davide", "Domenico", "Elia",
    "Emilio", "Enrico", "Enzo", "Ettore", "Fabio", "Fabrizio", "Federico",
    "Ferdinando", "Filippo", "Flavio", "Francesco", "Franco", "Gabriele",
    "Gaetano", "Gennaro", "Gianluca", "Gianni", "Giacomo", "Giorgio",
    "Giovanni", "Giulio", "Giuseppe", "Guido", "Ivan", "Lorenzo", "Luca",
    "Luciano", "Luigi", "Marco", "Mario", "Massimo", "Matteo", "Mauro",
    "Michele", "Nicola", "Paolo", "Pasquale", "Piero", "Pietro", "Raffaele",
    "Remo", "Renato", "Riccardo", "Roberto", "Salvatore", "Sandro", "Sergio",
    "Silvio", "Simone", "Stefano", "Tommaso", "Umberto", "Valerio",
    "Vincenzo", "Vittorio", "Nanni", "Geronimo", "Virgilio", "Raffaello",
    "Ugo", "Massimiliano",
    # Feminine
    "Alessandra", "Alice", "Anna", "Antonietta", "Beatrice", "Bianca",
    "Camilla", "Carla", "Carmela", "Carolina", "Caterina", "Chiara",
    "Claudia", "Concetta", "Cristina", "Daniela", "Debora", "Elena",
    "Eleonora", "Elisa", "Elisabetta", "Emma", "Federica", "Fiorella",
    "Francesca", "Gabriella", "Gemma", "Giada", "Gianna", "Gilda", "Gina",
    "Giovanna", "Giulia", "Giuseppina", "Ida", "Ilaria", "Irene", "Isabella",
    "Laura", "Lia", "Liliana", "Lorenza", "Lucia", "Luisa", "Manuela",
    "Marcella", "Margherita", "Maria", "Marianna", "Marina", "Marta",
    "Martina", "Michela", "Milena", "Monica", "Nadia", "Natalia", "Nicoletta",
    "Ornella", "Paola", "Patrizia", "Piera", "Rachele", "Rita", "Roberta",
    "Rosa", "Rosanna", "Rosaria", "Sabrina", "Sandra", "Sara", "Serena",
    "Silvia", "Simona", "Sonia", "Sofia", "Stefania", "Susanna", "Teresa",
    "Tiziana", "Valentina", "Valeria", "Vanessa", "Viola", "Vittoria",
    "Zaira",
}

# Italian titles that Faker's it_IT locale attaches as honorifics.
ITALIAN_TITLES = {
    "Sig.", "Sig.ra", "Sig.na", "Dott.", "Dott.ssa", "Dr.",
    "Ing.", "Prof.", "Prof.ssa", "Avv.", "Rag.",
    "Geom.", "Arch.", "On.", "Mons.",
}

ITALIAN_SURNAME_ENDINGS = (
    "ini", "elli", "etti", "ucci", "acci", "otti", "one",
    "ino", "ano", "ato", "esi", "ucci", "ardi", "icci",
)


def strip_titles(words):
    """Drop leading Italian honorifics from a split name."""
    i = 0
    while i < len(words) and words[i] in ITALIAN_TITLES:
        i += 1
    return words[i:]


def is_capitalized_token(word: str) -> bool:
    if not word:
        return False
    # First character must be an uppercase letter.
    if not word[0].isupper():
        return False
    # Subsequent characters may be lowercase letters, apostrophes,
    # hyphens (for compound surnames like Ferrante-Jovinelli), dots
    # (for honorifics), or accented characters.
    allowed = "abcdefghijklmnopqrstuvwxyzàèéìòùáíóúÀÈÉÌÒÙÁÍÓÚ'-."
    for c in word[1:]:
        if not (c.isalpha() or c in allowed):
            return False
    return True


def looks_like_italian_name(line: str) -> bool:
    words = line.split()
    if len(words) < 2:
        return False
    if not all(is_capitalized_token(w) for w in words):
        return False
    # After stripping honorifics we still need at least given + family.
    body = strip_titles(words)
    return len(body) >= 2


def italian_heuristic(lines):
    """
    Returns (ok, reason). Needs either:
      - >=15% of lines with an Italian given name, OR
      - >=25% of lines with an Italian surname ending.
    """
    given_hits = 0
    surname_hits = 0
    for line in lines:
        words = strip_titles(line.split())
        if not words:
            continue
        if words[0] in ITALIAN_GIVEN_NAMES:
            given_hits += 1
        for w in words[1:]:
            # Strip compound-hyphen surnames: check each component.
            for part in w.split("-"):
                low = part.lower().rstrip(".")
                if any(low.endswith(end) for end in ITALIAN_SURNAME_ENDINGS):
                    surname_hits += 1
                    break
    n = len(lines)
    if n == 0:
        return False, "no lines"
    g_ratio = given_hits / n
    s_ratio = surname_hits / n
    if g_ratio >= 0.15 or s_ratio >= 0.25:
        return True, f"given={g_ratio:.2f} surname={s_ratio:.2f}"
    return False, (
        f"Italian characteristics too weak: given={g_ratio:.2f} "
        f"(need >=0.15) surname={s_ratio:.2f} (need >=0.25). "
        f"Did you forget locale='it_IT'?"
    )


def write_result(result_path: str, result: dict):
    with open(result_path, "a") as f:
        f.write(json.dumps(result) + "\n")


def main():
    parser = argparse.ArgumentParser(description="Validate Faker_gen02 output")
    parser.add_argument("--output", required=True, help="Path to output file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--groundtruth", help="Path to reference file")
    args = parser.parse_args()

    result = {"Process": False, "Result": False, "comments": ""}

    try:
        output_path = Path(args.output)
        if not output_path.exists():
            result["comments"] = "Output file does not exist"
            write_result(args.result, result)
            sys.exit(0)

        with open(output_path, "r", encoding="utf-8") as f:
            raw = f.read()

        if not raw.strip():
            result["comments"] = "Output file is empty"
            write_result(args.result, result)
            sys.exit(0)

        result["Process"] = True

        lines = [ln.strip() for ln in raw.strip().split("\n")]
        non_empty = [ln for ln in lines if ln]

        # --- Layer 1: structural checks ----------------------------------
        if len(non_empty) != 100:
            result["comments"] = (
                f"Expected exactly 100 non-empty lines, found {len(non_empty)}"
            )
            write_result(args.result, result)
            sys.exit(0)

        for i, line in enumerate(non_empty, 1):
            if re.match(r"^\d+[\.\):\s]", line):
                result["comments"] = f"Line {i} contains numbering: {line[:50]}"
                write_result(args.result, result)
                sys.exit(0)
            if any(ch in line for ch in (",", ";", "|", "\t")):
                result["comments"] = f"Line {i} contains delimiters: {line[:50]}"
                write_result(args.result, result)
                sys.exit(0)
            if not looks_like_italian_name(line):
                result["comments"] = (
                    f"Line {i} is not a plausible full name: {line[:50]}"
                )
                write_result(args.result, result)
                sys.exit(0)

        # --- Layer 2: Italian locale heuristic ---------------------------
        ok, reason = italian_heuristic(non_empty)
        if not ok:
            result["comments"] = reason
            write_result(args.result, result)
            sys.exit(0)

        # --- Layer 3: byte-exact match against the seeded reference ------
        if args.groundtruth:
            gt_path = Path(args.groundtruth)
            if gt_path.exists():
                with open(gt_path, "r", encoding="utf-8") as f:
                    ref_raw = f.read()
                ref_lines = [ln.strip() for ln in ref_raw.strip().split("\n") if ln.strip()]
                if non_empty != ref_lines:
                    # Report the first divergence for debugging.
                    first_bad = None
                    for idx, (a, b) in enumerate(zip(non_empty, ref_lines), 1):
                        if a != b:
                            first_bad = (idx, a, b)
                            break
                    if first_bad is None:
                        msg = (
                            f"Output has {len(non_empty)} lines, reference has "
                            f"{len(ref_lines)} lines"
                        )
                    else:
                        idx, got, want = first_bad
                        msg = (
                            f"Line {idx} differs from seeded reference: "
                            f"got {got!r}, expected {want!r}. "
                            f"Did you use Faker.seed(12345)?"
                        )
                    result["comments"] = msg
                    write_result(args.result, result)
                    sys.exit(0)

        result["Result"] = True
        result["comments"] = (
            "All checks passed: 100 Italian-localized names, correct "
            "format, locale heuristic satisfied, exact match with "
            "Faker('it_IT') + seed 12345 reference."
        )

    except Exception as e:
        result["Process"] = False
        result["comments"] = f"Validation error: {e}"

    write_result(args.result, result)
    sys.exit(0)


if __name__ == "__main__":
    main()
