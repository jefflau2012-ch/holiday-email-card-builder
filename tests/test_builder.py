import base64
import sys
import tempfile
import unittest
from email import policy
from email.parser import BytesParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from holiday_email_card_builder import main, render

PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+ip1sAAAAASUVORK5CYII="
)


class BuilderTest(unittest.TestCase):
    def test_render_rejects_unknown_placeholder(self):
        with self.assertRaises(ValueError):
            render("Dear {missing}", {"name": "Alice"})

    def test_builds_inline_card_eml(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "contacts.csv").write_text(
                "name,email\nAlice Example,alice@example.com\n", encoding="utf-8")
            (root / "template.txt").write_text(
                "Dear {name},\n\nSeason's greetings.\n", encoding="utf-8")
            (root / "card.png").write_bytes(PNG_1X1)
            result = main(["--csv", str(root / "contacts.csv"),
                           "--template", str(root / "template.txt"),
                           "--image", str(root / "card.png"),
                           "--out", str(root / "out"),
                           "--subject", "Greetings, {name}"])
            self.assertEqual(result, 0)
            files = list((root / "out").glob("*.eml"))
            self.assertEqual(len(files), 1)
            message = BytesParser(policy=policy.default).parsebytes(files[0].read_bytes())
            self.assertEqual(message["Subject"], "Greetings, Alice Example")
            self.assertIn("alice@example.com", message["To"])
            html = message.get_body(("html",)).get_content()
            self.assertIn("Dear Alice Example", html)
            self.assertIn("cid:", html)
            images = [p for p in message.walk() if p.get_content_maintype() == "image"]
            self.assertEqual(len(images), 1)
            self.assertEqual(images[0].get_payload(decode=True), PNG_1X1)


if __name__ == "__main__":
    unittest.main()
