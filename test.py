"""Fetch a fresh Fremont browser session and test the token endpoint."""

import asyncio
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent / "backend"))
from app.crawler.browser_cookies import browser_cookie_header


async def main() -> None:
    cookies = await browser_cookie_header(
        "https://www.fremont.gov/government/agenda-center/",
        domain="fremont.gov",
        wait_seconds=3,
    )
    headers = {
        "accept": "application/json, text/plain, */*",
        "accept-language": "en-US,en;q=0.7",
        "cache-control": "no-cache",
        "content-length": "0",
        "cookie": cookies,
        "origin": "https://www.fremont.gov",
        "pragma": "no-cache",
        "priority": "u=1, i",
        "referer": "https://www.fremont.gov/government/agenda-center/",
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-origin",
        "sec-gpc": "1",
        "user-agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36",
    }
    url = "https://www.fremont.gov/home/showdocument"
    querystring = {"id":"18245"}
    #response = requests.post("https://www.fremont.gov/Home/GetToken", headers=headers, timeout=30)

    response = requests.get(url, headers=headers, params=querystring)
    print("HTTP COOKIES present", response.status_code)
    #print(response.text)


if __name__ == "__main__":
    asyncio.run(main())

import requests

url = "https://www.fremont.gov/home/showdocument"

querystring = {"id":"18245"}

headers = {"user-agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36"}

response = requests.get(url, headers=headers, params=querystring)

print("no cookies---", response.status_code)