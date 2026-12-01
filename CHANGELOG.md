# Changelog

Changes to the MrScraper community tool (`mrscraper_tool.py`). The project
follows [Semantic Versioning](https://semver.org/).

## 0.5.0 - 2026-12-01

- Parameters, descriptions, and requests follow MrScraper's Standard Service
  Reference v1.3 (30 November 2026), like MrScraper MCP server 0.7.0. Every
  function and parameter description uses the reference's text, with the
  parameter names it mentions in snake_case (`browser_rendering`,
  `wait_for_selector`).
- Parameters with a default are always sent, and Open WebUI shows the default
  in the tool spec: `timeout` (300), `warm_start` and `block_resources`
  (false), `max_age` (0), `screenshot` (false on `scrape_html` and
  `scrape_json`, `full` on `get_screenshot`), `prompt` ("Extract all data as
  complete as possible.") and `html` (true) on `scrape_json`, and
  `num_results` (10). None (the model's null) sends the default. 0.4.0 sent
  `timeout`, `warm_start`, `block_resources`, `prompt`, and `num_results` only
  when set. `browser_rendering`, `wait_for_selector`, `geo_code`,
  `max_retries`, `token_cap`, `cookies`, and `country` are still sent only when
  set.
- Breaking: `scrape_html` `screenshot` is a boolean (was `full`, `top`, or
  `<width>x<height>[-<zoom>]`). True captures a screenshot, sends
  `browserRendering=true`, and returns JSON with `html` and `screenshot`.
  Custom screenshot sizes stay on `get_screenshot`.
- `wait_for_selector` sends `browserRendering=true`, also when
  `browser_rendering` is false.
- New parameters: `token_cap` (integer, 0 or more) on `scrape_html`,
  `scrape_markdown`, `get_screenshot`, and `scrape_json`; `cookies` (name=value
  pairs separated by semicolons, sent as given) on `scrape_html`,
  `scrape_markdown`, and `get_screenshot`.
- Query fields are sent in the reference's order, for example `scrape_html`:
  `url`, `html`, `markdown`, `browserRendering`, `timeout`, `warmStart`,
  `blockResources`, `waitForSelector`, `geoCode`, `saveResult`, `tokenCap`,
  `maxAge`, `maxRetries`, `screenshot`, `cookies`. Signatures list parameters
  in the reference's order too (changed on `scrape_markdown`, `get_screenshot`,
  and `scrape_json`).
- The HTTP deadline of the page functions stays `timeout` plus 30 seconds (330
  by default). Minimum Open WebUI version stays 0.6.11.

## 0.4.0 - 2026-11-24

- Parameters follow MrScraper's API reference and integration parameter spec,
  like MrScraper MCP server 0.6.0. The `scrape_html`, `scrape_markdown`, and
  `get_screenshot` descriptions and every parameter description use the new
  text.
- Removed parameters: `super`, `proxy`, `proxy_country`, `wait_until`,
  `return_cookie`, and `save_result` on the page functions, `html` on
  `scrape_markdown`, and `html` and `markdown` on `get_screenshot`.
- Optional parameters default to None and are sent only when the model sets
  them, so the API's defaults apply: `browser_rendering`, `timeout`,
  `warm_start`, `block_resources`, `wait_for_selector`, `geo_code`,
  `max_retries`, `prompt`, `country`, and `num_results`. 0.3.0 always sent
  `timeout=300`, `geoCode=us`, `proxyCountry=us`, `super=false`,
  `waitUntil=domcontentloaded`, `browserRendering=false`, and more.
- The four page functions always send `saveResult=true` and send `maxAge=0`
  unless `max_age` (new, 0 to 604800000 ms) is set. `timeout` accepts 1 to 330.
- `scrape_html` takes `screenshot` (`full`, `top`, or `<width>x<height>` with an
  optional `-<zoom>`). `get_screenshot` accepts the same custom sizes and no
  longer asks for HTML; `scrape_markdown` no longer asks for HTML.
  `scrape_json` takes `wait_for_selector`, `warm_start`, and
  `block_resources`, and `html` defaults to true.
- Minimum Open WebUI version stays 0.6.11: earlier versions cannot load tools
  with optional parameters.
- Added stubbed tests (`tests/`) that pin the exact request of each function.
