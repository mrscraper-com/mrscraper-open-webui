"""Stubbed tests for mrscraper_tool.py: the exact request of each function. No API calls.

Run from the repository root:
    uv run --with httpx --with pydantic --with pytest pytest -q
"""

import asyncio
import inspect
import json
import re
import sys
from pathlib import Path
from urllib.parse import parse_qsl

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import mrscraper_tool

KEY = "atk_testtesttesttest"
# Placeholder values from MrScraper's integration examples.
PAGE_URL = "https://www.scrapethissite.com"
BRAND_URL = "https://mrscraper.com"
JSON_URL = "https://mrscraper.com/pricing"
API = "https://api.mrscraper.com/"
REMOVED = ("super", "proxy", "proxy_country", "wait_until", "return_cookie", "save_result", "action")


class Api:
    """Records every request the tool sends and answers it without the network."""

    def __init__(self) -> None:
        self.requests: list[httpx.Request] = []
        self.deadlines: list[float] = []
        self.response = httpx.Response(200, json={"success": True})

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        return self.response

    def sent(self) -> httpx.Request:
        assert len(self.requests) == 1
        return self.requests[0]


@pytest.fixture
def api(monkeypatch: pytest.MonkeyPatch) -> Api:
    recorder = Api()
    real_client = httpx.AsyncClient

    def client(**kwargs):
        recorder.deadlines.append(kwargs["timeout"])
        return real_client(transport=httpx.MockTransport(recorder.handle), **kwargs)

    monkeypatch.setattr(mrscraper_tool.httpx, "AsyncClient", client)
    return recorder


@pytest.fixture
def tools() -> mrscraper_tool.Tools:
    instance = mrscraper_tool.Tools()
    instance.valves.api_key = KEY
    return instance


def run(coroutine) -> dict:
    return json.loads(asyncio.run(coroutine))


def query(request: httpx.Request) -> list[tuple[str, str]]:
    return parse_qsl(request.url.query.decode(), keep_blank_values=True)


# Defaults only: exactly what each function sends when the model sets nothing optional.
def test_status(api, tools):
    api.response = httpx.Response(200, json={"data": {"token": "kept", "tokenLimit": 1}})
    result = run(tools.status())
    request = api.sent()
    assert (request.method, str(request.url)) == ("GET", "https://api.app.mrscraper.com/api/v1/subscription-accounts")
    assert request.headers["x-api-token"] == KEY
    assert request.headers["authorization"] == f"Bearer {KEY}"
    assert result["data"] == {"data": {"token": "kept", "tokenLimit": 1}}
    assert api.deadlines == [600]


def test_scrape_html_defaults(api, tools):
    run(tools.scrape_html(PAGE_URL))
    request = api.sent()
    assert request.method == "GET"
    assert str(request.url) == (
        f"{API}?url=https%3A%2F%2Fwww.scrapethissite.com&html=true&markdown=false&timeout=300"
        "&warmStart=false&blockResources=false&saveResult=true&maxAge=0&screenshot=false"
    )
    assert request.content == b""
    assert api.deadlines == [330]


def test_scrape_markdown_defaults(api, tools):
    run(tools.scrape_markdown(PAGE_URL))
    assert str(api.sent().url) == (
        f"{API}?url=https%3A%2F%2Fwww.scrapethissite.com&markdown=true&html=false&screenshot=false"
        "&timeout=300&warmStart=false&blockResources=false&saveResult=true&maxAge=0"
    )
    assert api.deadlines == [330]


def test_get_screenshot_defaults(api, tools):
    run(tools.get_screenshot(PAGE_URL))
    assert str(api.sent().url) == (
        f"{API}?url=https%3A%2F%2Fwww.scrapethissite.com&screenshot=full&html=false&markdown=false"
        "&browserRendering=true&timeout=300&saveResult=true&maxAge=0"
    )
    assert api.deadlines == [330]


def test_scrape_brand(api, tools):
    run(tools.scrape_brand(BRAND_URL))
    assert str(api.sent().url) == f"{API}?action=brand-scraping&url=https%3A%2F%2Fmrscraper.com&bundle=none"
    assert api.deadlines == [120]


def test_scrape_json_defaults(api, tools):
    run(tools.scrape_json(JSON_URL))
    request = api.sent()
    assert request.method == "GET"
    assert str(request.url) == (
        f"{API}?url=https%3A%2F%2Fmrscraper.com%2Fpricing&prompt=Extract+all+data+as+complete+as+possible."
        "&agent=general&html=true&timeout=300&warmStart=false&blockResources=false&saveResult=true"
        "&maxAge=0&screenshot=false"
    )
    assert api.deadlines == [330]


def test_web_search_defaults(api, tools):
    run(tools.web_search("  mrscraper pricing  "))
    assert str(api.sent().url) == f"{API}?action=websearch&query=mrscraper+pricing&numResults=10"
    assert api.deadlines == [120]


def test_none_sends_the_default_or_nothing(api, tools):
    """Open WebUI passes null from the model as None: a parameter with a default sends it, others are left out."""
    run(
        tools.scrape_html(
            PAGE_URL,
            browser_rendering=None,
            timeout=None,
            warm_start=None,
            block_resources=None,
            wait_for_selector=None,
            geo_code=None,
            max_age=None,
            max_retries=None,
            screenshot=None,
            token_cap=None,
            cookies=None,
        )
    )
    run(
        tools.scrape_json(
            JSON_URL, prompt=None, html=None, browser_rendering=None, timeout=None, screenshot=None, token_cap=None
        )
    )
    run(tools.get_screenshot(PAGE_URL, screenshot=None, max_age=None, geo_code=None, cookies=None))
    run(tools.web_search("mrscraper", country=None, num_results=None))
    assert [query(request) for request in api.requests] == [
        [
            ("url", PAGE_URL),
            ("html", "true"),
            ("markdown", "false"),
            ("timeout", "300"),
            ("warmStart", "false"),
            ("blockResources", "false"),
            ("saveResult", "true"),
            ("maxAge", "0"),
            ("screenshot", "false"),
        ],
        [
            ("url", JSON_URL),
            ("prompt", "Extract all data as complete as possible."),
            ("agent", "general"),
            ("html", "true"),
            ("timeout", "300"),
            ("warmStart", "false"),
            ("blockResources", "false"),
            ("saveResult", "true"),
            ("maxAge", "0"),
            ("screenshot", "false"),
        ],
        [
            ("url", PAGE_URL),
            ("screenshot", "full"),
            ("html", "false"),
            ("markdown", "false"),
            ("browserRendering", "true"),
            ("timeout", "300"),
            ("saveResult", "true"),
            ("maxAge", "0"),
        ],
        [("action", "websearch"), ("query", "mrscraper"), ("numResults", "10")],
    ]
    assert api.deadlines == [330, 330, 330, 120]


# Every input set: the query keeps the spec's order, and country codes go out in lowercase.
def test_scrape_html_all_inputs(api, tools):
    run(
        tools.scrape_html(
            PAGE_URL,
            browser_rendering=True,
            timeout=330,
            warm_start=True,
            block_resources=True,
            wait_for_selector="#results",
            geo_code="GB",
            max_age=86400000,
            max_retries=0,
            screenshot=True,
            token_cap=5000,
            cookies="session=abc123; theme=dark",
        )
    )
    request = api.sent()
    assert query(request) == [
        ("url", PAGE_URL),
        ("html", "true"),
        ("markdown", "false"),
        ("browserRendering", "true"),
        ("timeout", "330"),
        ("warmStart", "true"),
        ("blockResources", "true"),
        ("waitForSelector", "#results"),
        ("geoCode", "gb"),
        ("saveResult", "true"),
        ("tokenCap", "5000"),
        ("maxAge", "86400000"),
        ("maxRetries", "0"),
        ("screenshot", "true"),
        ("cookies", "session=abc123; theme=dark"),
    ]
    assert str(request.url).endswith("&screenshot=true&cookies=session%3Dabc123%3B+theme%3Ddark")
    assert api.deadlines == [360]


def test_scrape_markdown_all_inputs(api, tools):
    run(
        tools.scrape_markdown(
            PAGE_URL,
            browser_rendering=False,
            timeout=120,
            warm_start=True,
            block_resources=True,
            wait_for_selector="main",
            geo_code="ID",
            max_age=3600000,
            max_retries=2,
            token_cap=0,
            cookies="cookie_name=value",
        )
    )
    assert query(api.sent()) == [
        ("url", PAGE_URL),
        ("markdown", "true"),
        ("html", "false"),
        ("screenshot", "false"),
        ("browserRendering", "true"),
        ("timeout", "120"),
        ("warmStart", "true"),
        ("blockResources", "true"),
        ("waitForSelector", "main"),
        ("geoCode", "id"),
        ("saveResult", "true"),
        ("tokenCap", "0"),
        ("maxAge", "3600000"),
        ("maxRetries", "2"),
        ("cookies", "cookie_name=value"),
    ]
    assert api.deadlines == [150]


def test_get_screenshot_all_inputs(api, tools):
    run(
        tools.get_screenshot(
            PAGE_URL,
            screenshot="1920x1080-75",
            timeout=60,
            wait_for_selector=".chart",
            geo_code="US",
            max_age=0,
            max_retries=1,
            token_cap=20,
            cookies="session=abc123",
        )
    )
    assert query(api.sent()) == [
        ("url", PAGE_URL),
        ("screenshot", "1920x1080-75"),
        ("html", "false"),
        ("markdown", "false"),
        ("browserRendering", "true"),
        ("timeout", "60"),
        ("waitForSelector", ".chart"),
        ("geoCode", "us"),
        ("saveResult", "true"),
        ("tokenCap", "20"),
        ("maxAge", "0"),
        ("maxRetries", "1"),
        ("cookies", "session=abc123"),
    ]
    assert api.deadlines == [90]


def test_scrape_json_all_inputs(api, tools):
    run(
        tools.scrape_json(
            JSON_URL,
            prompt="Extract each plan with name and price.",
            html=False,
            browser_rendering=True,
            timeout=200,
            warm_start=True,
            block_resources=True,
            wait_for_selector="#pricing",
            geo_code="SG",
            max_age=1000,
            max_retries=3,
            screenshot=True,
            token_cap=100,
        )
    )
    assert query(api.sent()) == [
        ("url", JSON_URL),
        ("prompt", "Extract each plan with name and price."),
        ("agent", "general"),
        ("html", "false"),
        ("browserRendering", "true"),
        ("timeout", "200"),
        ("warmStart", "true"),
        ("blockResources", "true"),
        ("waitForSelector", "#pricing"),
        ("geoCode", "sg"),
        ("saveResult", "true"),
        ("tokenCap", "100"),
        ("maxAge", "1000"),
        ("maxRetries", "3"),
        ("screenshot", "true"),
    ]
    assert api.deadlines == [230]


def test_web_search_all_inputs(api, tools):
    run(tools.web_search("mrscraper", country="ID", num_results=20))
    assert query(api.sent()) == [("action", "websearch"), ("query", "mrscraper"), ("country", "id"), ("numResults", "20")]


@pytest.mark.parametrize(
    ("function", "url", "kwargs", "expected"),
    [
        ("scrape_html", PAGE_URL, {}, None),
        ("scrape_html", PAGE_URL, {"browser_rendering": False}, "false"),
        ("scrape_html", PAGE_URL, {"browser_rendering": True}, "true"),
        ("scrape_html", PAGE_URL, {"screenshot": False, "browser_rendering": False}, "false"),
        ("scrape_html", PAGE_URL, {"screenshot": True}, "true"),
        ("scrape_html", PAGE_URL, {"screenshot": True, "browser_rendering": False}, "true"),
        ("scrape_html", PAGE_URL, {"wait_for_selector": "#results"}, "true"),
        ("scrape_html", PAGE_URL, {"wait_for_selector": "#results", "browser_rendering": False}, "true"),
        ("scrape_markdown", PAGE_URL, {}, None),
        ("scrape_markdown", PAGE_URL, {"browser_rendering": False}, "false"),
        ("scrape_markdown", PAGE_URL, {"wait_for_selector": "main", "browser_rendering": False}, "true"),
        ("scrape_json", JSON_URL, {}, None),
        ("scrape_json", JSON_URL, {"screenshot": True}, None),
        ("scrape_json", JSON_URL, {"browser_rendering": False}, "false"),
        ("scrape_json", JSON_URL, {"wait_for_selector": "#pricing", "browser_rendering": False}, "true"),
    ],
)
def test_browser_rendering_is_sent_as_set_and_forced_when_needed(api, tools, function, url, kwargs, expected):
    run(getattr(tools, function)(url, **kwargs))
    assert dict(query(api.sent())).get("browserRendering") == expected


def test_scrape_json_switches_to_post_above_8000_characters(api, tools):
    fixed = (
        f"{API}?url=https%3A%2F%2Fmrscraper.com%2Fpricing&prompt=&agent=general&html=true&timeout=300"
        "&warmStart=false&blockResources=false&saveResult=true&maxAge=0&screenshot=false"
    )
    longest = "x" * (8000 - len(fixed))
    run(tools.scrape_json(JSON_URL, prompt=longest))
    run(tools.scrape_json(JSON_URL, prompt=longest + "x"))
    run(tools.scrape_json(JSON_URL, prompt=longest + "x", wait_for_selector="#pricing", token_cap=50))
    get, post, post_with_options = api.requests
    assert (get.method, len(str(get.url))) == ("GET", 8000)
    assert post.method == "POST"
    assert str(post.url) == (
        f"{API}?html=true&timeout=300&warmStart=false&blockResources=false&saveResult=true&maxAge=0&screenshot=false"
    )
    assert json.loads(post.content) == {"url": JSON_URL, "prompt": longest + "x", "agent": "general"}
    assert post.headers["content-type"] == "application/json"
    assert str(post_with_options.url) == (
        f"{API}?html=true&browserRendering=true&timeout=300&warmStart=false&blockResources=false"
        "&waitForSelector=%23pricing&saveResult=true&tokenCap=50&maxAge=0&screenshot=false"
    )


@pytest.mark.parametrize(
    ("function", "kwargs"),
    [
        ("scrape_html", {"url": "ftp://example.com"}),
        ("scrape_html", {"url": PAGE_URL, "timeout": 0}),
        ("scrape_html", {"url": PAGE_URL, "timeout": 331}),
        ("scrape_html", {"url": PAGE_URL, "timeout": True}),
        ("scrape_html", {"url": PAGE_URL, "warm_start": "true"}),
        ("scrape_html", {"url": PAGE_URL, "block_resources": 1}),
        ("scrape_html", {"url": PAGE_URL, "geo_code": "usa"}),
        ("scrape_html", {"url": PAGE_URL, "max_age": -1}),
        ("scrape_html", {"url": PAGE_URL, "max_age": 604800001}),
        ("scrape_html", {"url": PAGE_URL, "max_retries": -1}),
        ("scrape_html", {"url": PAGE_URL, "browser_rendering": "true"}),
        ("scrape_html", {"url": PAGE_URL, "browser_rendering": "true", "screenshot": True}),
        ("scrape_html", {"url": PAGE_URL, "wait_for_selector": "  "}),
        ("scrape_html", {"url": PAGE_URL, "wait_for_selector": "x" * 501}),
        ("scrape_html", {"url": PAGE_URL, "screenshot": "full"}),
        ("scrape_html", {"url": PAGE_URL, "token_cap": -1}),
        ("scrape_html", {"url": PAGE_URL, "token_cap": 1.5}),
        ("scrape_html", {"url": PAGE_URL, "token_cap": "100"}),
        ("scrape_html", {"url": PAGE_URL, "cookies": ""}),
        ("scrape_html", {"url": PAGE_URL, "cookies": {"session": "abc123"}}),
        ("scrape_markdown", {"url": PAGE_URL, "cookies": ""}),
        ("get_screenshot", {"url": PAGE_URL, "screenshot": "FULL"}),
        ("get_screenshot", {"url": PAGE_URL, "screenshot": True}),
        ("get_screenshot", {"url": PAGE_URL, "screenshot": "99x800"}),
        ("get_screenshot", {"url": PAGE_URL, "screenshot": "1280x3841"}),
        ("get_screenshot", {"url": PAGE_URL, "screenshot": "12800x800"}),
        ("get_screenshot", {"url": PAGE_URL, "screenshot": "1280x800-24"}),
        ("get_screenshot", {"url": PAGE_URL, "screenshot": "1280x800-301"}),
        ("get_screenshot", {"url": PAGE_URL, "token_cap": -1}),
        ("scrape_json", {"url": JSON_URL, "prompt": ""}),
        ("scrape_json", {"url": JSON_URL, "prompt": "   "}),
        ("scrape_json", {"url": JSON_URL, "html": "false"}),
        ("scrape_json", {"url": JSON_URL, "screenshot": "full"}),
        ("scrape_json", {"url": JSON_URL, "token_cap": -1}),
        ("web_search", {"query": "   "}),
        ("web_search", {"query": "x" * 1001}),
        ("web_search", {"query": "mrscraper", "country": "usa"}),
        ("web_search", {"query": "mrscraper", "num_results": 9}),
        ("web_search", {"query": "mrscraper", "num_results": 101}),
    ],
)
def test_invalid_inputs_raise_before_any_request(api, tools, function, kwargs):
    with pytest.raises(ValueError):
        asyncio.run(getattr(tools, function)(**kwargs))
    assert api.requests == []


def test_range_limits_are_accepted(api, tools):
    run(tools.scrape_html(PAGE_URL, timeout=1, max_age=604800000, wait_for_selector="x" * 500, token_cap=0, cookies="a=b"))
    run(tools.get_screenshot(PAGE_URL, screenshot="100x100-25"))
    run(tools.get_screenshot(PAGE_URL, screenshot="3840x3840-300"))
    run(tools.web_search("x" * 1000, num_results=100))
    assert len(api.requests) == 4


# Parameter names and descriptions from MrScraper's Standard Service Reference v1.3 (2026-11-30),
# with the parameter names they mention in snake_case.
DESCRIPTIONS = {
    "url": "Absolute HTTP or HTTPS URL of the page to process.",
    "browser_rendering": (
        "Whether to load the page in a browser: true enables it, false disables it unless required. Omit to try"
        " without a browser first and switch automatically if blocked. wait_for_selector forces true."
    ),
    "timeout": (
        "Maximum seconds to wait for the page to fully load before the request times out. Increase for slow or"
        " complex pages."
    ),
    "warm_start": "Warm up session before going directly to the target URL.",
    "block_resources": (
        "Block images, fonts, and stylesheets from loading. Speeds up scraping and reduces bandwidth usage."
    ),
    "wait_for_selector": (
        "Pause until a specific CSS selector or text appears on the page. Useful for content that loads"
        " asynchronously after the initial page load. Requires a rendered page. Setting this parameter"
        " automatically forces browser_rendering to true."
    ),
    "geo_code": "Two-letter country code to load the page from, sent in lowercase.",
    "max_age": (
        "Return a cached result of the same request when it is newer than the selected age. Set to 0 to always"
        " fetch fresh results. A cached result costs the same tokens as the original scrape."
    ),
    "max_retries": "Maximum number of retries, as a nonnegative integer. Omit this parameter for no limit.",
    "token_cap": (
        "Maximum total tokens the scrape and its retries can use. Automatic retries are bounded by this cap, so"
        " the total tokens for a single run stay at or below the value you set. Omit for no limit."
    ),
    "cookies": (
        "Cookies to send to the target site, as name=value pairs separated by semicolons (URL-encoded), for"
        " pages behind a login session. The gateway sends them as the Cookie header and never forwards the"
        " parameter itself. A standard Cookie request header works too; this parameter wins when both are"
        " sent. Requests with cookies skip the result cache."
    ),
    "prompt": (
        "Describe the data shape you want back (e.g. fields like title, price, rating). This prompt only parses"
        " the scraped content. It cannot instruct the scraper flow itself."
    ),
    "html": "Whether to include the page HTML in the response.",
    "query": "Search query text, trimmed before sending, containing 1 to 1000 characters.",
    "country": "Two-letter country code to search from, sent in lowercase.",
    "num_results": (
        "Number of search results to request, as an integer from 10 to 100. Fewer results may be returned."
    ),
}
SCREENSHOT_DESCRIPTIONS = {
    "scrape_html": (
        "Capture a screenshot too (forces browser rendering). Set to true to include a screenshot, or false"
        " (default) for none."
    ),
    "get_screenshot": (
        "full (default) captures the entire scroll height, top captures the first viewport, or a custom size"
        " WIDTHxHEIGHT with optional -ZOOM, e.g. 1280x800 or 1920x1080-75. Width/height 100 to 3840, zoom 25"
        " to 300."
    ),
    "scrape_json": "Whether to include a base64 screenshot in the response.",
}
REQUIRED = inspect.Parameter.empty
FUNCTIONS = {
    "status": (
        "Return the raw account status API response without summarizing, redacting body fields, or adding"
        " calculated fields.",
        {},
    ),
    "scrape_html": (
        "Retrieve the raw HTML of a page. Browser rendering is optional.",
        {
            "url": REQUIRED,
            "browser_rendering": None,
            "timeout": 300,
            "warm_start": False,
            "block_resources": False,
            "wait_for_selector": None,
            "geo_code": None,
            "max_age": 0,
            "max_retries": None,
            "screenshot": False,
            "token_cap": None,
            "cookies": None,
        },
    ),
    "scrape_markdown": (
        "Retrieve a page as clean Markdown. Browser rendering is optional.",
        {
            "url": REQUIRED,
            "browser_rendering": None,
            "timeout": 300,
            "warm_start": False,
            "block_resources": False,
            "wait_for_selector": None,
            "geo_code": None,
            "max_age": 0,
            "max_retries": None,
            "token_cap": None,
            "cookies": None,
        },
    ),
    "get_screenshot": (
        "Capture a base64 PNG screenshot of the full page, the first viewport, or a custom viewport. Browser"
        " rendering is always enabled.",
        {
            "url": REQUIRED,
            "screenshot": "full",
            "timeout": 300,
            "wait_for_selector": None,
            "geo_code": None,
            "max_age": 0,
            "max_retries": None,
            "token_cap": None,
            "cookies": None,
        },
    ),
    "scrape_brand": (
        "Extract a website's colors, typography, logos, and social links as JSON.",
        {"url": REQUIRED},
    ),
    "scrape_json": (
        "Extract structured JSON from a page using a natural-language prompt.",
        {
            "url": REQUIRED,
            "prompt": "Extract all data as complete as possible.",
            "html": True,
            "browser_rendering": None,
            "timeout": 300,
            "warm_start": False,
            "block_resources": False,
            "wait_for_selector": None,
            "geo_code": None,
            "max_age": 0,
            "max_retries": None,
            "screenshot": False,
            "token_cap": None,
        },
    ),
    "web_search": (
        "Search the web and return ranked results with titles, URLs, descriptions, and sources.",
        {"query": REQUIRED, "country": None, "num_results": 10},
    ),
}


@pytest.mark.parametrize("name", FUNCTIONS)
def test_signature_and_docstring_follow_the_spec(name):
    description, defaults = FUNCTIONS[name]
    method = getattr(mrscraper_tool.Tools, name)
    parameters = {
        key: parameter.default
        for key, parameter in inspect.signature(method).parameters.items()
        if key != "self" and not key.startswith("__")
    }
    assert parameters == defaults
    assert list(parameters) == list(defaults)
    assert not set(parameters) & set(REMOVED)
    lines = [line.strip() for line in method.__doc__.strip().splitlines()]
    assert lines[0] == description
    # Open WebUI 0.6.11 reads each ":param name: description" from a single line.
    documented = dict(re.match(r":param (\w+):\s*(.+)", line).groups() for line in lines[1:])
    assert list(documented) == list(defaults)
    expected = {**DESCRIPTIONS, "screenshot": SCREENSHOT_DESCRIPTIONS.get(name)}
    assert documented == {key: expected[key] for key in documented}


def test_only_the_seven_functions_are_public():
    public = [name for name in vars(mrscraper_tool.Tools) if not name.startswith("_") and name != "Valves"]
    assert public == list(FUNCTIONS)
