"""模型响应的 JSON 解析兜底：纯 JSON / 围栏 / 夹杂解释 / 无法解析。"""

import unittest

from app.llm.client import LLMClient

parse = LLMClient._parse_json


class ParseJsonTest(unittest.TestCase):
    def test_plain_json(self):
        self.assertEqual(parse('{"title": "看板"}'), {"title": "看板"})

    def test_fenced_json(self):
        raw = '```json\n{"title": "看板"}\n```'
        self.assertEqual(parse(raw), {"title": "看板"})

    def test_json_with_surrounding_text(self):
        raw = '好的，规格如下：\n{"title": "看板", "sections": []}\n希望有帮助'
        self.assertEqual(parse(raw)["title"], "看板")

    def test_non_json_returns_none(self):
        self.assertIsNone(parse("抱歉，我无法完成"))
        self.assertIsNone(parse(""))

    def test_json_array_is_rejected(self):
        # 规格必须是对象，数组不算有效结果
        self.assertIsNone(parse("[1, 2, 3]"))


if __name__ == "__main__":
    unittest.main()
