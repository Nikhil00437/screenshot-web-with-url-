import os
import sys
from datetime import datetime
from urllib.parse import urlparse
from typing import Optional, Dict, Any, List

SCREENSHOTS_DIR = os.path.join("data", "screenshots")
VIEWPORTS = {
    "desktop": {"width": 1920, "height": 1080},
    "tablet": {"width": 768, "height": 1024},
    "mobile": {"width": 375, "height": 812},
}

try:
    from playwright.sync_api import sync_playwright
    from playwright.sync_api import TimeoutError as PlaywrightTimeout
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False

class ScreenshotCapture:
    def __init__(self, output_dir: str = SCREENSHOTS_DIR):
        if not PLAYWRIGHT_AVAILABLE:
            raise ImportError(
                "Playwright is required for screenshots. Install with:\n"
                "  pip install playwright && python -m playwright install chromium"
            )
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)

    def _generate_filename(self, url: str, suffix: str = "") -> str:
        parsed = urlparse(url)
        domain = parsed.netloc.replace(".", "_").replace(":", "_")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return os.path.join(self.output_dir, f"{domain}{suffix}_{timestamp}.png")

    def capture_full_page(
        self,
        url: str,
        viewport: str = "desktop",
        output_path: Optional[str] = None,
        wait_seconds: float = 2.0,
    ) -> Dict[str, Any]:
        vp = VIEWPORTS.get(viewport, VIEWPORTS["desktop"])
        if output_path is None:
            output_path = self._generate_filename(url, f"_{viewport}_full")
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                context = browser.new_context(viewport=vp)
                page = context.new_page()
                page.goto(url, wait_until="networkidle", timeout=30000)
                page.wait_for_timeout(int(wait_seconds * 1000))
                page.screenshot(path=output_path, full_page=True)
                title = page.title()
                browser.close()
            return {
                "url": url,
                "viewport": viewport,
                "resolution": f"{vp['width']}x{vp['height']}",
                "output_path": output_path,
                "title": title,
                "timestamp": datetime.now().isoformat(),
                "type": "full_page",
            }
        except PlaywrightTimeout:
            return {"url": url, "error": "Page load timed out"}
        except Exception as e:
            return {"url": url, "error": str(e)}

    def capture_element(
        self,
        url: str,
        selector: str,
        viewport: str = "desktop",
        output_path: Optional[str] = None,
        wait_seconds: float = 2.0,
    ) -> Dict[str, Any]:
        vp = VIEWPORTS.get(viewport, VIEWPORTS["desktop"])
        if output_path is None:
            output_path = self._generate_filename(url, f"_{viewport}_element")
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                context = browser.new_context(viewport=vp)
                page = context.new_page()
                page.goto(url, wait_until="networkidle", timeout=30000)
                page.wait_for_timeout(int(wait_seconds * 1000))
                element = page.query_selector(selector)
                if element is None:
                    browser.close()
                    return {
                        "url": url,
                        "selector": selector,
                        "error": f"Element not found: {selector}",
                    }
                element.screenshot(path=output_path)
                title = page.title()
                browser.close()
            return {
                "url": url,
                "selector": selector,
                "viewport": viewport,
                "resolution": f"{vp['width']}x{vp['height']}",
                "output_path": output_path,
                "title": title,
                "timestamp": datetime.now().isoformat(),
                "type": "element",
            }
        except PlaywrightTimeout:
            return {"url": url, "error": "Page load timed out"}
        except Exception as e:
            return {"url": url, "error": str(e)}

    def capture_multi_viewport(self,url: str,viewports: Optional[List[str]] = None,) -> List[Dict[str, Any]]:
        if viewports is None:
            viewports = list(VIEWPORTS.keys())
        results: List[Dict[str, Any]] = []
        for vp_name in viewports:
            print(f"  📐 Capturing {vp_name} viewport...")
            result = self.capture_full_page(url, viewport=vp_name)
            results.append(result)
            if "error" in result:
                print(f"  ❌ {vp_name}: {result['error']}")
            else:
                print(f"  ✅ {vp_name}: {result['output_path']}")
        return results

if __name__ == "__main__":
    try:
        capture = ScreenshotCapture()
        url = input("🔗 Enter URL to capture: ").strip()
        if not url:
            print("❌ No URL provided.")
            sys.exit(1)
        print(f"\n📸 Capturing screenshots for: {url}\n")
        results = capture.capture_multi_viewport(url)
        print("\n📊 Summary:")
        for r in results:
            if "error" in r:
                print(f"  ❌ Error: {r['error']}")
            else:
                print(f"  ✅ {r['viewport']} → {r['output_path']}")
    except KeyboardInterrupt:
        print("\n\n👋 Cancelled.")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)