from dataclasses import FrozenInstanceError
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

    def test_minimal_removes_only_a_delineated_opening_hesitation(self):
        original = "Um, review Parser_v2(42), um, without editing API_v2."
        result = Optimizer().run(original)
        self.assertEqual(result.decision, "OPTIMIZE")
        self.assertEqual(result.text, "review Parser_v2(42), um, without editing API_v2.")
        self.assertEqual(result.original, original)
        self.assertEqual(len(result.patches), 1)

    def test_overlapping_hesitations_keep_the_words_in_conflict(self):
        for original in ("Uh, um, report the exit code.", "嗯，呃，保留原有目录。"):
            with self.subTest(original=original):
                result = Optimizer().run(original)
                self.assertEqual(result.decision, "PASSTHROUGH")
                self.assertEqual(result.text, original)
                self.assertEqual(result.patches, ())

    def test_known_interior_fillers_with_asr_errors_are_left_intact(self):
        for original in (
            "检查一下，嗯，断点点的位置，保持文件不变。",
            "保留，呃，，原有路径 /opt/cache。",
            "Check, um, the exit exit code without fixes.",
        ):
            with self.subTest(original=original):
                result = Optimizer().run(original)
                self.assertEqual(result.text, original)
                self.assertEqual(result.decision, "PASSTHROUGH")

    def test_old_interior_patch_is_rejected_on_submission(self):
        original = "Check, um, the exit exit code without fixes."
        patch = Patch(5, 10, ", um,", ",", "filler", "Hesitation bounded by two commas")
        with self.assertRaisesRegex(ValueError, "could not be verified"):
            apply_patches(original, (patch,), "Minimal")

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

    def test_current_rule_set_has_no_eligible_model_edits(self):
        optimizer = Optimizer(lambda *_: self.fail("model called"))
        for mode, text in (
            ("Minimal", "Review, um, Parser_v2 under the limit of 42."),
            ("Minimal", "Um, review Parser_v2 under the limit of 42."),
            ("Raw", "Um, review Parser_v2."),
            ("Structured", "Ask: explain API_v2; then Debug: reproduce E503."),
        ):
            with self.subTest(mode=mode, text=text):
                self.assertEqual(optimizer.run(text, mode).model_calls, 0)
