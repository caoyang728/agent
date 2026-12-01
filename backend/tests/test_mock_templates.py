"""MOCK 模板：意图识别、模板选择、增量改主题产生真实 diff。"""

import unittest

from app.llm import mock


class DetectKindTest(unittest.TestCase):
    def test_landing(self):
        self.assertEqual(mock.detect_kind("做一个手冲咖啡订阅落地页", None), "landing")

    def test_landing_beats_form_when_prompt_mentions_both(self):
        # "落地页 + 订阅表单" 曾经被误判成表单类
        prompt = "做一个手冲咖啡订阅落地页，包含三档价格表和订阅表单"
        self.assertEqual(mock.detect_kind(prompt, None), "landing")

    def test_kanban(self):
        self.assertEqual(mock.detect_kind("做一个团队任务看板，支持拖拽", None), "kanban")

    def test_form(self):
        self.assertEqual(mock.detect_kind("做一个线下活动报名表", None), "form")

    def test_personal(self):
        self.assertEqual(mock.detect_kind("做一个开发者个人主页", None), "personal")

    def test_falls_back_when_prompt_is_empty(self):
        self.assertEqual(mock.detect_kind("", None), "landing")


class RenderHtmlTest(unittest.TestCase):
    def test_renders_requested_kind(self):
        spec = mock.mock_spec("做一个团队任务看板", None, "看板")
        html = mock.render_html("做一个团队任务看板", None, spec)
        self.assertIn("data-col=", html)
        self.assertTrue(html.lstrip().startswith("<!DOCTYPE html>"))
        self.assertTrue(html.rstrip().endswith("</html>"))

    def test_incremental_color_edit_patches_base(self):
        base = mock.render_html("做一个落地页", None, mock.mock_spec("做一个落地页", None, "落地页"))
        self.assertIn("--primary:#059669", base)

        spec = mock.mock_spec("把主色调换成蓝色", {"__html__": base}, "落地页")
        updated = mock.render_html("把主色调换成蓝色", base, spec)
        self.assertIn("--primary:#2563eb", updated)
        # 只改颜色：其余内容应保持一致
        self.assertEqual(len(updated), len(base))

    def test_colorless_edit_regenerates_same_kind(self):
        base = mock.render_html("做一个报名表", None, mock.mock_spec("做一个报名表", None, "报名"))
        spec = mock.mock_spec("再加一个备注字段", {"__html__": base}, "报名")
        updated = mock.render_html("再加一个备注字段", base, spec)
        self.assertIn("提交报名", updated)


if __name__ == "__main__":
    unittest.main()
