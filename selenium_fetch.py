from __future__ import annotations

from ebay_title.http_fetch import _strip_ebay_suffix


def fetch_title_selenium(url: str, timeout: int = 45) -> str:
    try:
        from selenium.common.exceptions import TimeoutException, WebDriverException
        from selenium.webdriver import Chrome
        from selenium.webdriver.chrome.options import Options
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support import expected_conditions as EC
        from selenium.webdriver.support.ui import WebDriverWait
    except ImportError as e:
        raise RuntimeError(
            "Selenium is not installed. Run: py -m pip install -r requirements-selenium.txt "
            "(Chrome must be installed; Selenium 4+ uses Selenium Manager for chromedriver.)"
        ) from e

    opts = Options()
    opts.add_argument("--headless=new")
    opts.add_argument("--disable-gpu")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
    )

    driver = Chrome(options=opts)
    try:
        driver.set_page_load_timeout(timeout)
        driver.get(url)
        wait = WebDriverWait(driver, timeout)

        try:
            meta = wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, 'meta[property="og:title"]'))
            )
            content = meta.get_attribute("content")
            if content and content.strip():
                return _strip_ebay_suffix(content.strip())
        except TimeoutException:
            pass

        for sel in (
            "h1.x-item-title__mainTitle",
            '[data-testid="x-item-title"] h1',
            "h1.it-ttl",
            "h1",
        ):
            try:
                el = WebDriverWait(driver, 8).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, sel))
                )
                text = el.text.strip()
                if text and len(text) > 3:
                    return _strip_ebay_suffix(text)
            except (TimeoutException, WebDriverException):
                continue
    finally:
        driver.quit()

    raise RuntimeError("Selenium could not read og:title or a suitable h1")
