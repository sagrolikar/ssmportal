import unittest
from pathlib import Path

from flask import Flask
from flask_login import LoginManager

from hello_ssm_demo import register_hello_ssm_demo_routes


ROOT = Path(__file__).resolve().parents[1]


class HelloSSMDemoTests(unittest.TestCase):
    def setUp(self):
        self.app = Flask(
            __name__,
            template_folder=str(ROOT / "templates"),
            static_folder=str(ROOT / "static"),
        )
        self.app.secret_key = "test-only"
        login_manager = LoginManager(self.app)
        login_manager.user_loader(lambda _user_id: None)
        self.app.add_url_rule("/", "index", lambda: "portal")
        register_hello_ssm_demo_routes(self.app)
        self.client = self.app.test_client()

    def test_demo_page_renders_without_database_or_login(self):
        response = self.client.get("/hello")
        self.assertEqual(response.status_code, 200)
        body = response.get_data(as_text=True)
        self.assertIn("SSM HELLO", body)
        self.assertIn("Fictional demo", body)
        self.assertIn("AI सेवा जोडलेली नाही", body)
        self.assertIn("संभाषणाचा इतिहास", body)

    def test_demo_route_does_not_expose_chat_data_api(self):
        response = self.client.post("/api/hello/chat", json={"message": "student marks"})
        self.assertEqual(response.status_code, 404)

    def test_homepage_has_a_single_hello_entry_without_changing_existing_controls(self):
        homepage = (ROOT / "templates" / "organization_index.html").read_text(
            encoding="utf-8"
        )
        self.assertEqual(homepage.count("hello_ssm_demo.hello_ssm_demo"), 1)
        self.assertIn("id=\"liveDateTimeBox\"", homepage)
        self.assertIn("id=\"notificationBtn\"", homepage)
        self.assertIn("scrolling-notice-bar", homepage)

    def test_demo_answers_are_scripted_fictional_content(self):
        page = (ROOT / "templates" / "hello-ssm" / "index.html").read_text(
            encoding="utf-8"
        )
        self.assertIn("काल्पनिक", page)
        self.assertIn("const answers =", page)
        self.assertIn("window.SpeechRecognition || window.webkitSpeechRecognition", page)
        self.assertNotIn("fetch(", page)
        self.assertNotIn("/api/", page)


if __name__ == "__main__":
    unittest.main()
