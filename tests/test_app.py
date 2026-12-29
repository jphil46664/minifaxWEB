import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

temp = tempfile.TemporaryDirectory()
os.environ["FAX_DB"] = str(Path(temp.name) / "test.db")
os.environ["FAX_PIN"] = "test-only"
os.environ["FAX_SIMULATION"] = "1"
import app

class MinifaxTests(unittest.TestCase):
    def setUp(self):
        app.last_print = float("-inf")
        with app.sqlite3.connect(app.DB) as db:
            db.execute("DELETE FROM messages")
        self.client = app.app.test_client()

    def send(self, **overrides):
        data = dict(sender="Test", message="Hello", pin="test-only")
        data.update(overrides)
        return self.client.post("/send", data=data)

    def test_simulation(self):
        self.assertEqual(self.send().status_code, 303)
        response = self.client.get("/")
        self.assertIn(b"Hello", response.data)
        self.assertIn(b"simulated", response.data)

    def test_wrong_pin(self):
        self.assertEqual(self.send(pin="wrong").status_code, 403)

    def test_length(self):
        self.assertEqual(self.send(message="x"*501).status_code, 400)

    def test_rate_limit(self):
        self.send()
        self.assertEqual(self.send().status_code, 429)

    def test_failure_retains_message(self):
        with patch("app.print_message", side_effect=RuntimeError("offline")):
            self.assertEqual(self.send().status_code, 303)
        self.assertIn(b"failed", self.client.get("/").data)

    def test_escape(self):
        self.send(message="<script>alert(1)</script>")
        self.assertNotIn(b"<script>", self.client.get("/").data)

if __name__ == "__main__":
    unittest.main()
