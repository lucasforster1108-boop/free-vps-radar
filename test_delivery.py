import unittest
from unittest.mock import Mock, patch
import radar


class Delivery(unittest.TestCase):
    def setUp(self):
        self.target = dict(name="A", url="https://example.invalid", mode="keyword_absent",
                           keyword="sold out", required_text="VPS")
        self.state = {"A": radar.OUT}

    def check(self, body, sender):
        return radar.run_once({"targets":[self.target]}, self.state,
                              fetch_fn=lambda url: body, send_fn=sender)

    def test_false_positives(self):
        sender = Mock()
        for text in ("", "   ", "login page", "VPS sold out"):
            self.assertEqual(self.check(text, sender), [])
            self.assertEqual(self.state["A"], radar.OUT)
        sender.assert_not_called()

    def test_retry(self):
        sender = Mock(side_effect=[False, TimeoutError(), True])
        for expected in ([], [], ["A"], []):
            self.assertEqual(self.check("VPS available", sender), expected)
        self.assertEqual(sender.call_count, 3)
        self.assertEqual(self.state["A"], radar.IN)

    def test_empty_keyword(self):
        self.target["keyword"] = "  "
        with self.assertRaises(ValueError):
            radar.classify(self.target, "VPS")

    def test_console(self):
        with patch.dict(radar.os.environ, {}, clear=True):
            self.check("VPS", radar.send_telegram)
            self.assertEqual(self.state["A"], radar.IN)
