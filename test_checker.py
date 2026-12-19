import unittest
from pathlib import Path

from checker import _read_example, check_answer


class CheckerTests(unittest.TestCase):
    def check_example(self, filename):
        path = Path(__file__).parent / "examples" / filename
        reference, answer = _read_example(path)
        self.assertTrue(reference, f"{filename} has no reference text")
        self.assertTrue(answer, f"{filename} has no answer text")
        verdicts = check_answer(reference, answer)
        self.assertTrue(verdicts, f"{filename} produced no claim verdicts")
        self.assertTrue(all(v.reference_sentence and v.reason for v in verdicts))
        return verdicts

    def test_supported_example(self):
        verdicts = self.check_example("supported.txt")
        self.assertTrue(all(v.verdict == "supported" for v in verdicts))

    def test_partial_example_includes_supported_claims_and_wrong_number(self):
        verdicts = self.check_example("partial.txt")
        self.assertEqual([v.verdict for v in verdicts],
                         ["supported", "supported", "unsupported"])
        self.assertIn("Numbers differ", verdicts[-1].reason)

    def test_unsupported_example_flags_wrong_number_and_extra_claim(self):
        verdicts = self.check_example("unsupported.txt")
        self.assertEqual([v.verdict for v in verdicts], ["unsupported", "unsupported"])
        self.assertIn("Numbers differ", verdicts[0].reason)

    def test_unrelated_discount_claim_is_not_given_a_number_mismatch_reason(self):
        verdicts = self.check_example("unsupported.txt")
        discount_claim = next(v for v in verdicts if "20% discount" in v.claim)
        self.assertEqual(discount_claim.verdict, "unsupported")
        self.assertEqual(discount_claim.reason, "Not found in the reference.")


if __name__ == "__main__":
    unittest.main()
