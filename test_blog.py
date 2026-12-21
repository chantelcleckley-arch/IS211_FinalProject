"""Run with python test_blog.py in a separate process."""
import os
import tempfile
import unittest

sandbox = tempfile.TemporaryDirectory()
os.environ["BLOG_DIR"] = sandbox.name
from app import app

app.testing = True


class BlogTest(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.client.get("/login")

    def send(self, path, **fields):
        with self.client.session_transaction() as session:
            fields["token"] = session["token"]
        return self.client.post(path, data=fields, follow_redirects=True)

    def login(self):
        page = self.send("/login", username="chantel", password="Blocks!211")
        self.assertIn(b"My posts", page.data)

    def test_access(self):
        self.assertEqual(self.client.get("/dashboard").location, "/login")
        self.assertEqual(self.client.post("/login").status_code, 400)
        self.assertIn(b"Check your", self.send("/login", username="teacher", password="bad").data)
        self.login()
        self.assertEqual(self.client.get("/dashboard/edit/1").status_code, 404)
        self.assertEqual(self.send("/dashboard/1/delete").status_code, 404)
        self.send("/logout")
        self.assertEqual(self.client.get("/dashboard").status_code, 302)
        self.assertIn(b"A breath", self.send("/login", username="teacher", password="Paint!211").data)

    def test_posts(self):
        self.login()
        self.assertEqual(self.client.get("/dashboard/new").status_code, 200)
        self.send("/dashboard/new", title="Seed", new="Garden", body="<strong>Grow</strong><script>x</script>", draft="yes")
        self.assertEqual(self.client.get("/post/4").status_code, 404)
        self.send("/dashboard/4/publish")
        page = self.client.get("/").data
        self.assertLess(page.index(b"Seed"), page.index(b"How far"))
        self.assertIn(b"<strong>Grow</strong>", page)
        self.assertNotIn(b"<script>", page)
        self.assertNotIn(b"How far", self.client.get("/category/4").data)
        self.assertIn(b"Seed", self.client.get("/dashboard/edit/4").data)
        self.send("/dashboard/edit/4", title="Sprout", new="", topic="Garden", body="Green")
        self.assertIn(b"Sprout", self.client.get("/post/4").data)
        self.send("/dashboard/4/unpublish")
        self.assertNotIn(b"Sprout", self.client.get("/").data)
        self.assertNotIn(b"Sprout", self.send("/dashboard/4/delete").data)


if __name__ == "__main__":
    unittest.main()
