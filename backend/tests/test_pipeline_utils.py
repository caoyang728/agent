"""生成管线的纯函数测试：输出清洗、产物校验、指令摘要。"""

import unittest

from app.config import settings
from app.services.pipeline import _clean_output, _self_check, _validate
from app.services.versions import summarize

DOCTYPE = "<!DOCTYPE html>"


class CleanOutputTest(unittest.TestCase):
    def test_strips_markdown_fence(self):
        raw = "```html\n<!DOCTYPE html><html><body>hi</body></html>\n```"
        self.assertTrue(_clean_output(raw).startswith(DOCTYPE))
        self.assertTrue(_clean_output(raw).endswith("</html>"))

    def test_drops_leading_explanation(self):
        raw = "这是你要的页面：\n<!DOCTYPE html><html><body>ok</body></html>\n希望对你有帮助"
        cleaned = _clean_output(raw)
        self.assertEqual(cleaned, "<!DOCTYPE html><html><body>ok</body></html>")

    def test_handles_bare_html_tag(self):
        raw = "<html><body>x</body></html>"
        self.assertEqual(_clean_output(raw), raw)

    def test_empty_input(self):
        self.assertEqual(_clean_output(""), "")
        self.assertEqual(_clean_output("   \n "), "")


class ValidateTest(unittest.TestCase):
    def test_empty_is_invalid(self):
        self.assertEqual(_validate(""), "EMPTY")

    def test_missing_html_tag(self):
        self.assertEqual(_validate("<div>hi</div>"), "NO_HTML")

    def test_valid_document(self):
        self.assertIsNone(_validate("<!DOCTYPE html><html><body>ok</body></html>"))

    def test_too_large(self):
        big = "<html><body>" + "x" * (settings.max_html_bytes + 10) + "</body></html>"
        self.assertEqual(_validate(big), "TOO_LARGE")


class SelfCheckTest(unittest.TestCase):
    def test_complete_page_passes(self):
        html = (
            "<!DOCTYPE html><html><head><title>看板</title></head><body>"
            "<style>:root{--primary:#059669}</style><button>添加</button></body></html>"
        )
        self.assertEqual(_self_check(html), [])

    def test_reports_missing_pieces(self):
        issues = _self_check("<html><body><p>x</p></body></html>")
        self.assertIn("缺少 <title>", issues)
        self.assertIn("没有任何可交互元素", issues)
        self.assertIn("缺少主色变量 --primary", issues)

    def test_interactive_element_alone_is_enough(self):
        html = '<html><head><title>t</title></head><body style="--primary:#000"><form></form></body></html>'
        self.assertEqual(_self_check(html), [])


class SummarizeTest(unittest.TestCase):
    def test_strips_prompt_prefix(self):
        self.assertEqual(summarize("帮我做一个落地页", 20), "做一个落地页")

    def test_truncates_with_ellipsis(self):
        result = summarize("一二三四五六七八九十", 4)
        self.assertEqual(result, "一二三四…")

    def test_empty_fallback(self):
        self.assertEqual(summarize("   ", 10), "未命名")


if __name__ == "__main__":
    unittest.main()
