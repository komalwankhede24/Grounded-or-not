"""A small, dependency-free checker for claims against a reference text."""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path


WORD_RE = re.compile(r"[a-z]+|\d+(?:\.\d+)?", re.IGNORECASE)
SENTENCE_RE = re.compile(r"(?<=[.!?])\s+|\n+")
NEGATIONS = {
    "not", "no", "never", "cannot", "can't", "cant", "without",
    "neither", "nor", "n't",
}
STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
    "has", "have", "in", "is", "it", "of", "on", "or", "that", "the",
    "this", "to", "was", "were", "will", "with",
}
NUMBER_WORDS = {
    "zero": "0", "one": "1", "two": "2", "three": "3", "four": "4",
    "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9",
    "ten": "10", "eleven": "11", "twelve": "12", "thirteen": "13",
    "fourteen": "14", "fifteen": "15", "sixteen": "16", "seventeen": "17",
    "eighteen": "18", "nineteen": "19", "twenty": "20", "thirty": "30",
    "forty": "40", "fifty": "50", "sixty": "60", "seventy": "70",
    "eighty": "80", "ninety": "90", "hundred": "100", "thousand": "1000",
}


@dataclass
class Verdict:
    claim: str
    verdict: str
    reference_sentence: str
    reason: str


def _sentences(text: str) -> list[str]:
    return [part.strip() for part in SENTENCE_RE.split(text.strip()) if part.strip()]


def _tokens(text: str) -> list[str]:
    normalized_text = re.sub(r"n't\b", " not", text.lower().replace("’", "'"))
    found = WORD_RE.findall(normalized_text)
    normalized = []
    for word in found:
        if word in NUMBER_WORDS:
            normalized.append(NUMBER_WORDS[word])
        else:
            # A tiny plural normalization helps common variants such as product/products.
            if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
                word = word[:-1]
            normalized.append(word)
    return normalized


def _negation_count(tokens: list[str]) -> int:
    return sum(token in NEGATIONS for token in tokens)


def check_answer(reference_text: str, answer_text: str) -> list[Verdict]:
    """Return a simple lexical support assessment and the closest evidence sentence."""
    reference_sentences = _sentences(reference_text)
    results = []

    for claim in _sentences(answer_text):
        claim_tokens = _tokens(claim)
        claim_terms = {word for word in claim_tokens if word not in STOP_WORDS and word not in NEGATIONS}
        best_sentence = ""
        best_overlap: set[str] = set()
        best_score = 0.0

        for sentence in reference_sentences:
            ref_tokens = _tokens(sentence)
            ref_terms = {word for word in ref_tokens if word not in STOP_WORDS and word not in NEGATIONS}
            overlap = claim_terms & ref_terms
            score = len(overlap) / max(1, len(claim_terms))
            if score > best_score:
                best_sentence, best_overlap, best_score = sentence, overlap, score

        if not best_sentence:
            results.append(Verdict(claim, "unsupported", "(no reference sentence)",
                                   "The reference has no sentence with matching content words."))
            continue

        ref_tokens = _tokens(best_sentence)
        if best_score < 0.25:
            verdict = "unsupported"
            reason = "Not found in the reference."
        else:
            claim_numbers = {word for word in claim_tokens if word.isdigit()}
            ref_numbers = {word for word in ref_tokens if word.isdigit()}
            if claim_numbers and ref_numbers and claim_numbers != ref_numbers:
                verdict = "unsupported"
                reason = f"Numbers differ: claim has {sorted(claim_numbers)}, reference has {sorted(ref_numbers)}."
            elif (_negation_count(claim_tokens) % 2) != (_negation_count(ref_tokens) % 2):
                verdict = "unsupported"
                reason = "The claim and reference differ in negation, which can reverse the meaning."
            elif best_score >= 0.6:
                verdict = "supported"
                reason = f"The reference shares {len(best_overlap)} of {len(claim_terms)} content words, with matching numbers and negation."
            else:
                verdict = "partly supported"
                reason = f"The reference shares only {len(best_overlap)} of {len(claim_terms)} content words; some of the claim is not established."

        results.append(Verdict(claim, verdict, best_sentence, reason))
    return results


def _read_example(path: Path) -> tuple[str, str]:
    text = path.read_text(encoding="utf-8")
    match = re.search(r"(?ms)^REFERENCE:\s*\n(.*?)^ANSWER:\s*\n(.*)$", text)
    return (match.group(1).strip(), match.group(2).strip()) if match else ("", "")


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", help="Path to a text file containing the reference")
    parser.add_argument("--answer", help="Path to a text file containing the AI answer")
    parser.add_argument("--demo", action="store_true", help="Run the example files in examples/")
    args = parser.parse_args()

    if args.demo:
        paths = sorted((Path(__file__).parent / "examples").glob("*.txt"))
        for path in paths:
            reference, answer = _read_example(path)
            print(f"\n== {path.name} ==")
            if (not reference or not answer or reference.lower().startswith("add a reference")
                    or answer.lower().startswith("add a ")):
                print("Placeholder: add text after REFERENCE: and ANSWER: to run this case.")
                continue
            for item in check_answer(reference, answer):
                print(f"[{item.verdict}] {item.claim}\n  Evidence: {item.reference_sentence}\n  Reason: {item.reason}")
        return 0

    if not args.reference or not args.answer:
        parser.error("provide --reference and --answer, or use --demo")
    reference = Path(args.reference).read_text(encoding="utf-8")
    answer = Path(args.answer).read_text(encoding="utf-8")
    for item in check_answer(reference, answer):
        print(f"[{item.verdict}] {item.claim}\n  Evidence: {item.reference_sentence}\n  Reason: {item.reason}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
