import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


def button(app, label):
    return next(b for b in app.button if b.label == label)


class InterfaceTests(unittest.TestCase):
    def test_provider_selector(self):
        with TemporaryDirectory() as folder, patch.dict(
            os.environ, {"STUDY_PLANNER_DATA": str(Path(folder) / "state.json")}
        ):
            app = AppTest.from_file("app.py").run()
            app.selectbox[0].select("ollama").run()
            self.assertFalse(app.exception)
            self.assertTrue(any(w.value == "qwen2.5:3b" for w in app.text_input))
            self.assertFalse(any("API key" in w.label for w in app.text_input))
            app.selectbox[0].select("deepseek").run()
            self.assertFalse(app.exception)
            self.assertTrue(any("DeepSeek" in w.label for w in app.text_input))

    def test_create_log_replan_and_language(self):
        with TemporaryDirectory() as folder, patch.dict(
            os.environ, {"STUDY_PLANNER_DATA": str(Path(folder) / "state.json")}
        ):
            app = AppTest.from_file("app.py").run()
            self.assertFalse(app.exception)
            self.assertEqual(app.title[0].value, "Adaptive Study Planner")
            button(app, "Create plan").click().run()
            self.assertFalse(app.exception)
            self.assertTrue(app.dataframe)
            button(app, "Save study log").click().run()
            self.assertFalse(app.exception)
            self.assertTrue(app.metric)
            button(app, "Apply new budget").click().run()
            self.assertFalse(app.exception)
            app.sidebar.radio[0].set_value("中文").run()
            self.assertFalse(app.exception)
            self.assertEqual(app.title[0].value, "自适应学习规划助手")
            self.assertTrue((Path(folder) / "state.json").exists())

    def test_quiz_and_followup(self):
        questions = [{"question": f"Question {n}", "options": ["A", "B", "C", "D"],
                      "answer": 0, "explanation": "A"} for n in range(3)]
        with TemporaryDirectory() as folder, patch.dict(
            os.environ, {"STUDY_PLANNER_DATA": str(Path(folder) / "state.json")}
        ), patch("quiz.generate_quiz", return_value=questions):
            app = AppTest.from_file("app.py").run()
            button(app, "Create plan").click().run()
            next(w for w in app.text_input if w.label == "Topic").set_value("Python")
            app.text_area[0].set_value("Python uses functions to organise code.")
            next(w for w in app.text_input if w.label == "OpenAI API key").set_value("test-key")
            next(w for w in app.checkbox if w.label.startswith("Send these notes")).check()
            app.run()
            button(app, "Generate AI quiz").click().run()
            self.assertFalse(app.exception)
            for radio in app.radio:
                if not radio.label.startswith("Question"):
                    continue
                radio.set_value("B")
            button(app, "Submit answers").click().run()
            self.assertFalse(app.exception)
            button(app, "Add 15-minute follow-up for this topic").click().run()
            self.assertFalse(app.exception)
            from workflow import load_state
            state = load_state(Path(folder) / "state.json")
            self.assertEqual(state["quizzes"][0]["score"], 0)
            self.assertTrue(any(i["stage"] == "remedial" for i in state["items"]))


if __name__ == "__main__":
    unittest.main()
