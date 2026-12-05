import unittest
from lean4_drill.cli import audit_lean_source, check_step_answer, convert_unicode
from lean4_drill.data import DRILLS, TACTICS


class Lean4DrillTests(unittest.TestCase):
    def test_convert_unicode_handles_prefix_collisions(self):
        out = convert_unicode(r"\forall x \in \N, x \notin \empty \to x \le x \and x \ne 0")
        self.assertEqual(out, "∀ x ∈ ℕ, x ∉ ∅ → x ≤ x ∧ x ≠ 0")

    def test_audit_detects_sorry_admit_custom_axiom_and_ignores_comments(self):
        clean = """
        -- comment mentioning sorry and axiom
        /- block comment mentioning admit and unsafe -/
        theorem id_ok (P : Prop) (h : P) : P := by
          exact h
        """
        r_clean = audit_lean_source(clean, "clean.lean")
        self.assertTrue(r_clean["clean_static_scan"])
        self.assertEqual(r_clean["findings"], [])

        dirty = """
        axiom my_magic : False
        theorem bad : True := by
          sorry
        """
        r_dirty = audit_lean_source(dirty, "dirty.lean")
        self.assertFalse(r_dirty["clean_static_scan"])
        kinds = {f["kind"] for f in r_dirty["findings"]}
        self.assertIn("custom_axiom", kinds)
        self.assertIn("sorry", kinds)

    def test_drill_answers_and_one_shot_support_unicode_escapes(self):
        and_drill = next(d for d in DRILLS if d["id"] == "and-comm")
        ok, one_shot = check_step_answer(and_drill["steps"][0], r"exact \<h.2, h.1\>")
        self.assertTrue(ok)
        self.assertTrue(one_shot)

        ok2, one_shot2 = check_step_answer(and_drill["steps"][0], "constructor")
        self.assertTrue(ok2)
        self.assertFalse(one_shot2)

    def test_tactics_catalog_has_core_entries(self):
        for name in ("rfl", "exact", "intro", "rw", "apply", "constructor", "cases", "induction", "simp"):
            self.assertIn(name, TACTICS)


if __name__ == "__main__":
    unittest.main()
