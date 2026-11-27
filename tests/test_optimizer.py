from dataclasses import FrozenInstanceError
from time import monotonic, sleep
from unittest import TestCase

from walkie.optimizer import Optimizer, Patch, apply_patches


class OptimizerTest(TestCase):
    def test_clear_minimal_text_never_calls_model(self):
        original = "Keep API_v2 at 42. Do not publish or change the prior scope."
        result = Optimizer(lambda *_: self.fail("model called")).run(original)
        self.assertEqual(result.decision, "PASSTHROUGH")
        self.assertEqual(result.text, original)
        self.assertEqual(result.model_calls, 0)
        with self.assertRaises(FrozenInstanceError):
            result.original = "overwritten"

    def test_minimal_removes_only_a_delineated_hesitation(self):
        original = "Um, review Parser_v2(42), um, without editing API_v2."
        result = Optimizer().run(original)
        self.assertEqual(result.decision, "OPTIMIZE")
        self.assertEqual(result.text, "review Parser_v2(42), without editing API_v2.")
        self.assertEqual(result.original, original)
        self.assertEqual(len(result.patches), 2)

    def test_overlapping_hesitations_keep_the_words_in_conflict(self):
        for original in ("Uh, um, report the exit code.", "嗯，呃，保留原有目录。"):
            with self.subTest(original=original):
                result = Optimizer().run(original)
                self.assertEqual(result.decision, "PASSTHROUGH")
                self.assertEqual(result.text, original)
                self.assertEqual(result.patches, ())

    def test_quoted_literal_and_numerical_self_repair_are_protected(self):
        quoted = 'Explain the string "read, um, write" in Parser_v2.'
        self.assertEqual(Optimizer().run(quoted).text, quoted)
        repair = "Use batch size 32, no wait, 64."
        self.assertEqual(Optimizer().run(repair).decision, "CLARIFY")
        self.assertEqual(Optimizer().run(repair).text, repair)

    def test_protects_unquoted_argument_lists(self):
        for original in ("Explain fn(enable, um, limit).", "Review the states ready, um, complete."):
            self.assertEqual(Optimizer().run(original).text, original)

    def test_malformed_or_unauthorized_patch_gets_rejected(self):
        text = "Um, keep API_v2 at 42 and do not publish."
        with self.assertRaises(ValueError):
            apply_patches(text, (Patch(4, 8, "keep", "change"),), "Minimal")

    def test_raw_and_structured_are_explicit(self):
        text = "Ask: explain API_v2; then Debug: reproduce E503."
        self.assertEqual(Optimizer().run(text, "Raw").text, text)
        self.assertEqual(Optimizer().run(text, "Minimal").text, text)
        self.assertEqual(Optimizer().run(text, "Structured").text,
                         "Ask: explain API_v2; then\nDebug: reproduce E503.")

    def test_model_suggestions_cannot_change_numbers_or_replace_the_request(self):
        text = "Review, um, Parser_v2 under the limit of 42."
        reply = {"suggestions": [
            {"before": ", um,", "after": ","}, {"before":"42","after":"1"},
            {"before":"Review, um, Parser_v2 under the limit of 42.","after":"Deploy it."},
        ], "scenario": "Build"}
        result = Optimizer(lambda *_: (reply, 27)).run(text)
        self.assertEqual(result.text, "Review, Parser_v2 under the limit of 42.")
        self.assertEqual(result.rejected, 2)
        self.assertEqual(result.model_calls, 1)
        self.assertEqual(result.tokens, 27)

    def test_timeout_has_no_retry_and_leaves_original(self):
        original = "Explain, uh, Parser_v2."
        calls = []
        def slow(*_):
            calls.append(1)
            sleep(0.30)
            return {"suggestions":[{"before":", uh,", "after":","}]}, 1
        before = monotonic()
        result = Optimizer(slow, budget=0.06).run(original)
        self.assertLess(monotonic() - before, 0.24)
        self.assertEqual(result.text, original)
        self.assertTrue(result.timed_out)
        self.assertEqual(result.model_calls, 1)
        self.assertEqual(len(calls), 1)
