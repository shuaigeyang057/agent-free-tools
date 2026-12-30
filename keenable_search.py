#!/usr/bin/env python3
"""Keenable web search and page fetch helper.

Uses KEENABLE_API_KEY on the keyed endpoints when set;
--public (or no key) falls back to the keyless shared pool. Official docs: https://docs.keenable.ai/api-reference
"""

import argparse
import json
import sys
import urllib.error
import urllib.request
from urllib.parse import urlparse

import os


BASE_URL = "https://api.keenable.ai"
APP_TITLE = "Muse personal agent"
TIMEOUT_SECONDS = 60


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise RuntimeError("redirect refused, verify the endpoint")


def call_api(method, path, payload=None, public=False):
    url = BASE_URL + path
    data = None
    headers = {
        "Accept": "application/json",
        "X-Keenable-Title": APP_TITLE,
        "User-Agent": "Muse-Keenable-Connector/1.0",
    }
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"

    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    api_key = os.environ.get("KEENABLE_API_KEY")
    if not public and api_key:
        request.add_header("X-API-Key", api_key)
    opener = urllib.request.build_opener(NoRedirect())

    try:
        with opener.open(request, timeout=TIMEOUT_SECONDS) as response:
            body = response.read().decode("utf-8", errors="replace")
            result = json.loads(body) if body else {}
            rate_limit = {
                key: response.headers.get(key)
                for key in (
                    "X-RateLimit-Limit",
                    "X-RateLimit-Remaining",
                    "X-RateLimit-Reset",
                )
                if response.headers.get(key) is not None
            }
            if rate_limit and isinstance(result, dict):
                result["_rate_limit"] = rate_limit
            return result
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", errors="replace")
        try:
            detail = json.loads(body) if body else {}
        except json.JSONDecodeError:
            detail = {"error": body}
        print(
            json.dumps(
                {"http_status": error.code, "error": detail},
                ensure_ascii=False,
                indent=2,
            ),
            file=sys.stderr,
        )
        raise SystemExit(1)
    except (urllib.error.URLError, TimeoutError, RuntimeError) as error:
        print(json.dumps({"error": str(error)}, ensure_ascii=False), file=sys.stderr)
        raise SystemExit(1)


def print_json(value):
    print(json.dumps(value, ensure_ascii=False, indent=2))


def cmd_check(_args):
    print_json(call_api("GET", "/", public=True))


def cmd_search(args):
    if not 1 <= args.max_results <= 50:
        raise SystemExit("--max-results must be between 1 and 50")
    if args.snippet_max_length is not None and not 180 <= args.snippet_max_length <= 10000:
        raise SystemExit("--snippet-max-length must be between 180 and 10000")

    payload = {
        "query": args.query,
        "mode": args.mode,
        "max_results": args.max_results,
    }
    if args.site:
        payload["site"] = args.site
    if args.objective:
        payload["objective"] = args.objective[:1000]
    if args.snippet_max_length is not None:
        payload["snippet_max_length"] = args.snippet_max_length
    if args.published_after:
        payload["published_after"] = args.published_after
    if args.published_before:
        payload["published_before"] = args.published_before
    if args.exclude_domains:
        payload["exclude_domains"] = args.exclude_domains

    print_json(call_api("POST", "/v1/search/public" if args.public else "/v1/search", payload, public=args.public))


def cmd_fetch(args):
    if not 1 <= len(args.urls) <= 10:
        raise SystemExit("fetch accepts 1 to 10 URLs")
    for url in args.urls:
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise SystemExit(f"invalid URL: {url}")
    if args.max_chars < 1:
        raise SystemExit("--max-chars must be at least 1")

    content = {"max_chars": args.max_chars}
    if args.prompt:
        content["prompt"] = args.prompt

    payload = {"urls": args.urls, "content": content}
    if args.max_age_hours is not None:
        payload["retrieval"] = {"max_age_hours": args.max_age_hours}

    print_json(call_api("POST", "/v1/fetch/public" if args.public else "/v1/fetch", payload, public=args.public))


def main():
    parser = argparse.ArgumentParser(description="Keenable search and fetch (keyed by default)")
    subparsers = parser.add_subparsers(dest="command", required=True)

    check = subparsers.add_parser("check", help="Read the Keenable API index")
    check.set_defaults(func=cmd_check)

    search = subparsers.add_parser("search", help="Search the web")
    search.add_argument("query")
    search.add_argument("--max-results", type=int, default=10)
    search.add_argument("--mode", choices=("pro", "realtime"), default="pro")
    search.add_argument("--site")
    search.add_argument("--objective")
    search.add_argument("--snippet-max-length", type=int)
    search.add_argument("--published-after")
    search.add_argument("--published-before")
    search.add_argument("--exclude-domains", nargs="+")
    search.add_argument("--public", action="store_true", help="Use keyless public pool instead of the API key")
    search.set_defaults(func=cmd_search)

    fetch = subparsers.add_parser("fetch", help="Fetch 1 to 10 pages as markdown")
    fetch.add_argument("urls", nargs="+")
    fetch.add_argument("--max-chars", type=int, default=20000)
    fetch.add_argument("--prompt")
    fetch.add_argument("--max-age-hours", type=float)
    fetch.add_argument("--public", action="store_true", help="Use keyless public pool instead of the API key")
    fetch.set_defaults(func=cmd_fetch)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
