"""Play, finish, advance, and replay the bundled Zhihuishu-shaped player."""

import importlib.util
import functools
import threading
import unittest
from http.server import ThreadingHTTPServer

import test_browser_integration as integration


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


if __name__ == "__main__":
    unittest.main()
