"""The launch button opens the bundled platform picker."""

import unittest
from pathlib import Path

from gaybar_tools.launcher import (
    CHAOXING_URL, LAUNCHER_PAGE, ZHIHUISHU_URL, launcher_url,
)


class LauncherTests(unittest.TestCase):
    def test_picker_is_a_readable_local_file_url(self):
        url = launcher_url()
        self.assertTrue(url.startswith("file://"))
        self.assertTrue(LAUNCHER_PAGE.is_file())
        self.assertEqual(Path(url.removeprefix("file://")), LAUNCHER_PAGE.resolve())

    def test_picker_links_to_both_supported_platforms(self):
        html = LAUNCHER_PAGE.read_text(encoding="utf-8")
        self.assertIn(f'href="{CHAOXING_URL}"', html)
        self.assertIn(f'href="{ZHIHUISHU_URL}"', html)
        self.assertIn("学习通", html)
        self.assertIn("智慧树", html)


if __name__ == "__main__":
    unittest.main()
