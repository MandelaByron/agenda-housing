"""Reusable Playwright helper for sites that issue session cookies in a browser."""

from __future__ import annotations

from playwright.async_api import async_playwright


async def browser_cookie_header(
    page_url: str,
    *,
    domain: str | None = None,
    wait_seconds: float = 3,
) -> str:
    """Visit a page headlessly and return matching cookies as an HTTP header."""
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=True)
        try:
            context = await browser.new_context()
            page = await context.new_page()
            await page.goto(page_url, wait_until="domcontentloaded", timeout=60_000)
            if wait_seconds > 0:
                await page.wait_for_timeout(wait_seconds * 1000)
            cookies = await context.cookies(page_url)
            if domain:
                cookies = [cookie for cookie in cookies if cookie["domain"].lstrip(".").endswith(domain)]
            return "; ".join(f'{cookie["name"]}={cookie["value"]}' for cookie in cookies)
        finally:
            await browser.close()
