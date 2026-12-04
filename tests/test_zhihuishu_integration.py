"""Play, finish, advance, and replay the bundled Zhihuishu-shaped player."""

import importlib.util
import functools
import threading
import unittest
from http.server import ThreadingHTTPServer
from unittest.mock import Mock

import test_browser_integration as integration
from gaybar_tools.models import Answer


@unittest.skipUnless(importlib.util.find_spec("playwright"), "Playwright 未安装")
class ZhihuishuVideoIntegrationTests(unittest.TestCase):
    tearDownClass = integration.BrowserIntegrationTests.__dict__["tearDownClass"]
    setUp = integration.BrowserIntegrationTests.setUp
    launch = integration.BrowserIntegrationTests.launch

    @classmethod
    def setUpClass(cls):
        from gaybar_tools.browser import BrowserSession

        cls.BrowserSession = BrowserSession
        cls.executable = integration.browser_executable()
        if not cls.executable:
            raise unittest.SkipTest("未找到浏览器")
        cls.server = ThreadingHTTPServer(
            ("127.0.0.1", 0), functools.partial(
                integration.QuietHandler, directory=str(integration.DEMO)))
        cls.server_thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.server_thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.server.server_port}"

    def test_play_wait_for_end_click_next_and_repeat(self):
        self.launch("zhihuishu.html")
        self.assertEqual(self.browser.watch_zhihuishu(2), 2)
        metrics = self.browser.page.evaluate("window.zhsMetrics")
        self.assertEqual(metrics["playClicks"], 2)
        self.assertEqual(metrics["nextClicks"], 1)
        self.assertEqual(metrics["ended"], 2)
        self.assertEqual(metrics["playTrusted"], [True, True])
        self.assertEqual(metrics["nextTrusted"], [True])
        self.assertEqual(metrics["rates"], [])
        self.assertEqual(
            self.browser.page.locator("#lessonOrder").inner_text(),
            "0.1.2 本地智慧树视频二")
        video = self.browser.page.locator("video")
        self.assertTrue(video.evaluate("v => v.ended"))
        self.assertEqual(video.evaluate("v => v.playbackRate"), 1)

    def test_non_default_playback_rate_does_not_stop_playback(self):
        self.launch("zhihuishu.html")
        video = self.browser.page.locator("video")
        video.evaluate("v => { v.defaultPlaybackRate = 2; v.playbackRate = 2; }")
        self.assertEqual(self.browser.watch_zhihuishu(1), 1)
        self.assertEqual(video.evaluate("v => v.playbackRate"), 2)
        self.assertEqual(self.browser.page.evaluate("window.zhsMetrics.playClicks"), 1)

    def test_in_video_quiz_is_answered_closed_and_playback_resumes(self):
        self.launch("zhihuishu_quiz.html")
        solver = Mock()
        solver.solve.return_value = [Answer("zhs-q1", ("B",))]
        self.assertEqual(self.browser.watch_zhihuishu(1, on_quiz=solver.solve), 1)
        solver.solve.assert_called_once()
        questions, screenshot = solver.solve.call_args.args
        self.assertEqual(len(questions), 1)
        self.assertEqual(questions[0].kind, "boolean")
        self.assertEqual([option.label for option in questions[0].options], ["A", "B"])
        self.assertTrue(screenshot.startswith(b"\x89PNG"))
        metrics = self.browser.page.evaluate("window.zhsMetrics")
        self.assertEqual(metrics["quizShows"], 1)
        self.assertEqual(metrics["selected"], ["B"])
        self.assertTrue(metrics["correct"])
        self.assertEqual(metrics["closed"], 1)
        self.assertEqual(metrics["ended"], 1)
        self.assertEqual(metrics["playClicks"], 2)
        self.assertFalse(self.browser.page.locator("#playTopic-dialog").is_visible())

    def test_rejected_quiz_answer_uses_the_shown_correct_option(self):
        self.launch("zhihuishu_quiz.html")
        solver = Mock()
        solver.solve.return_value = [Answer("zhs-q1", ("A",))]
        self.assertEqual(self.browser.watch_zhihuishu(1, on_quiz=solver.solve), 1)
        metrics = self.browser.page.evaluate("window.zhsMetrics")
        self.assertEqual(metrics["selected"], ["A", "B"])
        self.assertTrue(metrics["correct"])
        self.assertEqual(metrics["closed"], 1)
        self.assertEqual(metrics["ended"], 1)

    def test_multiple_choice_accepts_multiple_model_answers(self):
        self.launch("zhihuishu_multi_quiz.html")
        solver = Mock()
        solver.solve.return_value = [Answer("zhs-q1", ("A", "C"))]
        self.assertEqual(self.browser.watch_zhihuishu(1, on_quiz=solver.solve), 1)
        questions, _screenshot = solver.solve.call_args.args
        self.assertEqual(questions[0].kind, "multiple")
        self.assertEqual([option.label for option in questions[0].options], ["A", "B", "C", "D"])
        metrics = self.browser.page.evaluate("window.zhsMetrics")
        self.assertEqual(metrics["selected"], ["A", "C"])
        self.assertTrue(metrics["correct"])
        self.assertEqual(metrics["closed"], 1)
        self.assertEqual(metrics["ended"], 1)

    def test_multiple_choice_wrong_set_uses_the_shown_answer_key(self):
        self.launch("zhihuishu_multi_quiz.html")
        solver = Mock()
        solver.solve.return_value = [Answer("zhs-q1", ("A", "B"))]
        self.assertEqual(self.browser.watch_zhihuishu(1, on_quiz=solver.solve), 1)
        metrics = self.browser.page.evaluate("window.zhsMetrics")
        self.assertTrue(metrics["correct"])
        self.assertEqual(metrics["closed"], 1)
        self.assertEqual(metrics["ended"], 1)
        labels = set(self.browser.page.evaluate(
            "[...document.querySelectorAll('.topic-item')]"
            ".filter(e => e.querySelector('.item-topic').classList.contains('active'))"
            ".map(e => e.dataset.value)"))
        self.assertEqual(labels, {"A", "C"})


if __name__ == "__main__":
    unittest.main()
