# MrScraper for Open WebUI

Give [Open WebUI](https://openwebui.com) models live web data from
[MrScraper](https://mrscraper.com): retrieve public pages as Markdown or HTML,
search the web, and check your MrScraper plan and token usage.

There are two ways to connect. Use the MCP server if you are an Open WebUI
admin on v0.6.31 or later; use the community tool otherwise.

## Option 1: MrScraper MCP server (admins, Open WebUI 0.6.31+)

1. Open **Admin Settings → External Tools** and click **+**.
2. Set **Type** to **MCP (Streamable HTTP)**.
3. Set **Server URL** to `https://mcp.mrscraper.com/mcp`.
4. Choose an **Auth** method:
   - **Bearer**, with a MrScraper API key from
     [app.mrscraper.com/api-tokens](https://app.mrscraper.com/api-tokens) as the
     key; or
   - **OAuth 2.1**, which registers Open WebUI with MrScraper through dynamic
     client registration and asks each user to sign in to MrScraper.
5. Save, then enable the server for the models that should use it.

The server provides seven tools: `status`, `scrapeHtml`, `scrapeMarkdown`,
`getScreenshot`, `scrapeBrand`, `scrapeJson`, and `webSearch`. OAuth
connections need `scrape:read` for the six scraping and search tools and
`account:read` for `status`. See the
[MCP server documentation](https://docs.mrscraper.com/docs/getting-started/mcp-server).

## Option 2: Community tool (Open WebUI 0.6.11+)

1. Open **Workspace → Tools** and click **+** (or import the tool from the
   Open WebUI community site).
2. Paste the contents of [`mrscraper_tool.py`](mrscraper_tool.py) and save.
   It uses `httpx`, which Open WebUI already includes.
3. Open the tool's **Valves** and set `api_key` to your MrScraper API key.
4. Enable the tool in a chat or on a model.

The tool offers the seven MrScraper services with the same descriptions and
parameters as the MCP server (parameter names in snake_case). The parameters
follow the [API Reference](https://docs.mrscraper.com/docs/api/overview):

| Function | What it does |
| --- | --- |
| `status` | Return the raw account status API response without summarizing, redacting body fields, or adding calculated fields. |
| `scrape_html` | Retrieve the raw HTML of a page. Browser rendering is optional. |
| `scrape_markdown` | Retrieve a page as clean Markdown. Browser rendering is optional. |
| `get_screenshot` | Capture a base64 PNG screenshot of the full page, the first viewport, or a custom viewport. Browser rendering is always enabled. |
| `scrape_brand` | Extract a website's colors, typography, logos, and social links as JSON. |
| `scrape_json` | Extract structured JSON from a page using a natural-language prompt. |
| `web_search` | Search the web and return ranked results with titles, URLs, descriptions, and sources. |

Parameters (`status` takes none, and `scrape_brand` takes only `url`). A
parameter with a default is always sent: Open WebUI shows the default in the
tool's spec, and the default is sent when the model leaves the parameter out
or sets it to null. A parameter without a default is sent only when the model
sets it:

| Parameter | Functions | Default | Description |
| --- | --- | --- | --- |
| `url` | all but `status` and `web_search` | Required | Absolute HTTP or HTTPS URL of the page to process. |
| `browser_rendering` | `scrape_html`, `scrape_markdown`, `scrape_json` | Not sent | Whether to load the page in a browser: true enables it, false disables it unless required. Omit to try without a browser first and switch automatically if blocked. wait_for_selector forces true. |
| `timeout` | `scrape_html`, `scrape_markdown`, `get_screenshot`, `scrape_json` | `300` | Maximum seconds to wait for the page to fully load before the request times out. Increase for slow or complex pages. |
| `warm_start` | `scrape_html`, `scrape_markdown`, `scrape_json` | `false` | Warm up session before going directly to the target URL. |
| `block_resources` | `scrape_html`, `scrape_markdown`, `scrape_json` | `false` | Block images, fonts, and stylesheets from loading. Speeds up scraping and reduces bandwidth usage. |
| `wait_for_selector` | `scrape_html`, `scrape_markdown`, `get_screenshot`, `scrape_json` | Not sent | Pause until a specific CSS selector or text appears on the page. Useful for content that loads asynchronously after the initial page load. Requires a rendered page. Setting this parameter automatically forces browser_rendering to true. |
| `geo_code` | same four | Not sent | Two-letter country code to load the page from, sent in lowercase. |
| `max_age` | same four | `0` | Return a cached result of the same request when it is newer than the selected age. Set to 0 to always fetch fresh results. A cached result costs the same tokens as the original scrape. |
| `max_retries` | same four | Not sent | Maximum number of retries, as a nonnegative integer. Omit this parameter for no limit. |
| `screenshot` | `scrape_html` | `false` | Capture a screenshot too (forces browser rendering). Set to true to include a screenshot, or false (default) for none. |
| `screenshot` | `get_screenshot` | `"full"` | full (default) captures the entire scroll height, top captures the first viewport, or a custom size WIDTHxHEIGHT with optional -ZOOM, e.g. 1280x800 or 1920x1080-75. Width/height 100 to 3840, zoom 25 to 300. |
| `screenshot` | `scrape_json` | `false` | Whether to include a base64 screenshot in the response. |
| `token_cap` | same four | Not sent | Maximum total tokens the scrape and its retries can use. Automatic retries are bounded by this cap, so the total tokens for a single run stay at or below the value you set. Omit for no limit. |
| `cookies` | `scrape_html`, `scrape_markdown`, `get_screenshot` | Not sent | Cookies to send to the target site, as name=value pairs separated by semicolons (URL-encoded), for pages behind a login session. The gateway sends them as the Cookie header and never forwards the parameter itself. A standard Cookie request header works too; this parameter wins when both are sent. Requests with cookies skip the result cache. |
| `prompt` | `scrape_json` | `"Extract all data as complete as possible."` | Describe the data shape you want back (e.g. fields like title, price, rating). This prompt only parses the scraped content. It cannot instruct the scraper flow itself. |
| `html` | `scrape_json` | `true` | Whether to include the page HTML in the response. |
| `query` | `web_search` | Required | Search query text, trimmed before sending, containing 1 to 1000 characters. |
| `country` | `web_search` | Not sent | Two-letter country code to search from, sent in lowercase. |
| `num_results` | `web_search` | `10` | Number of search results to request, as an integer from 10 to 100. Fewer results may be returned. |

Each function adds its fixed values: `html=true&markdown=false` for
`scrape_html`, `markdown=true&html=false&screenshot=false` for
`scrape_markdown`, `html=false&markdown=false&browserRendering=true` for
`get_screenshot`, `agent=general` for `scrape_json`,
`action=brand-scraping&bundle=none` for `scrape_brand`, and `action=websearch`
for `web_search`. The four page functions also send `saveResult=true`. Query
fields go in the order of MrScraper's Standard Service Reference; for example,
`scrape_html` with only a `url` sends
`GET https://api.mrscraper.com/?url=https%3A%2F%2Fexample.com&html=true&markdown=false&timeout=300&warmStart=false&blockResources=false&saveResult=true&maxAge=0&screenshot=false`.

`browser_rendering` is sent as set, and as `true` whenever `wait_for_selector`
is set or, on `scrape_html`, `screenshot` is true; `scrape_html` with
`screenshot` true returns JSON with `html` and `screenshot`. Country codes are
sent in lowercase, and `cookies` as given (query-encoded, for example
`cookies=cookie_name%3Dvalue`). `scrape_json` switches to a POST (with `url`,
`prompt`, and `agent` in the body) when its URL would exceed 8,000 characters.
The page functions wait for `timeout` plus 30 seconds (330 seconds by
default); `scrape_brand` and `web_search` wait 120 seconds.

Each function returns the response envelope as JSON text: `status_code`,
`data` (the API response body), `headers` (credential headers removed), and
`error` when the request fails (`status_code` is null for network failures and
timeouts). Scraping and search responses have credential fields redacted;
`status` returns the account response body unchanged. Invalid inputs and a
missing API key are reported before any request is sent.

Results longer than `max_characters` (Valve, default 100,000; 0 disables) are
cut, with a note. Screenshots are base64 text, so raise or disable the limit to
receive them whole.

## Data and permissions

Target URLs, search queries, and request options are sent to MrScraper's API
(any `cookies` go on to the target site), and the six scraping and search
functions use tokens from your MrScraper plan. Results of the four page
functions are also saved to your MrScraper dashboard.
Use them only for public or otherwise authorized content. See the
[Privacy Policy](https://mrscraper.com/privacy-policy) and
[Acceptable Use Policy](https://mrscraper.com/acceptable-use-policy).

Support: [support@mrscraper.com](mailto:support@mrscraper.com)

## Development

The tests stub HTTP and make no API calls:

```bash
uv run --with httpx --with pydantic --with pytest pytest -q
```

## License

[MIT](LICENSE)
