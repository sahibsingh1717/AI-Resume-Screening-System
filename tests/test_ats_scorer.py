import unittest
from src.ats_scorer import calculate_ats_score


class AtsScorerTests(unittest.TestCase):
    def test_score_is_bounded_and_breakdown_adds_up(self):
        text = """Jane Doe\njane@example.com\n+1 555 123 4567\nEducation\nExperience\nSkills\nProjects\nCertifications\nPython SQL\nBuilt project improving speed by 30%\n- Developed app\n- Tested model\n- Analyzed data\n"""
        result = calculate_ats_score(text, skills=["python", "sql", "pandas"])
        self.assertGreaterEqual(result["score"], 0)
        self.assertLessEqual(result["score"], 100)
        self.assertEqual(result["score"], sum(result["breakdown"].values()))

    def test_empty_resume_scores_zero(self):
        result = calculate_ats_score("")
        self.assertEqual(result["score"], 0)
        self.assertTrue(result["suggestions"])


if __name__ == "__main__":
    unittest.main()
