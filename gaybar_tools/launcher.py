"""Project-local platform picker opened by the launch button."""

from pathlib import Path

CHAOXING_URL = "https://i.chaoxing.com/"
ZHIHUISHU_URL = "https://onlineweb.zhihuishu.com/onlinestuh5"
LAUNCHER_PAGE = Path(__file__).with_name("launcher.html")


def launcher_url() -> str:
    """Return the picker as a file URL usable by Playwright."""
    return LAUNCHER_PAGE.resolve().as_uri()
