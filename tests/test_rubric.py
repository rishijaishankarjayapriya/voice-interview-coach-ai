import unittest
from interview_coach import score_answer, questions_for
from interview_coach.cli import STRONG
from interview_coach.rubric import WEIGHTS, grade_for

class TestRubric(unittest.TestCase):
    def test_weights_sum_to_one(self): self.assertAlmostEqual(sum(WEIGHTS.values()), 1.0)
    def test_strong_beats_weak(self):
        q = questions_for("ai_engineer")[0]
        self.assertGreater(score_answer(STRONG["ai_engineer"], q.keywords).total,
                           score_answer("It is good.", q.keywords).total + 40)
    def test_weak_feedback_names_missing(self):
        r = score_answer("It is good.", ["retrieval","vector","citation"])
        self.assertLess(r.total, 40); self.assertIn("retrieval", r.missing)
        self.assertTrue(any("Cover key concepts" in t for t in r.feedback))
    def test_deterministic(self):
        q = questions_for("data")[0]
        self.assertEqual(score_answer(STRONG["data"], q.keywords).total,
                         score_answer(STRONG["data"], q.keywords).total)
    def test_dimensions_present_and_bounded(self):
        r = score_answer(STRONG["backend"], questions_for("backend")[0].keywords)
        self.assertEqual(set(r.dimensions), set(WEIGHTS))
        self.assertTrue(all(0 <= v <= 1 for v in r.dimensions.values()))
    def test_empty_answer_scores_low(self):
        self.assertLess(score_answer("", ["yield"]).total, 20)
    def test_grades(self):
        self.assertEqual([grade_for(x) for x in (90,70,55,10)], ["A","B","C","D"])
if __name__ == "__main__": unittest.main()
