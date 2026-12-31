#!/usr/bin/env python3
"""Pull The Hidden Layer Substack RSS feed and bake latest posts into index.html.

Replaces the block between <!-- POSTS:START --> and <!-- POSTS:END -->.
With no posts, leaves the subscribe line. Exits 0 either way; the workflow
commits only when index.html changed.
"""
import html
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

FEED = "https://readthehiddenlayer.substack.com/feed"
SUBSTACK = "https://readthehiddenlayer.substack.com/"
MAX_POSTS = 5


def fetch_items():
    req = urllib.request.Request(FEED, headers={"User-Agent": "lhm.works feed pull"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = resp.read()
    root = ET.fromstring(data)
    items = []
    for item in root.iter("item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        pub = (item.findtext("pubDate") or "").strip()
        if not title or not link:
            continue
        date = ""
        try:
            date = parsedate_to_datetime(pub).strftime("%Y-%m-%d")
        except Exception:
            pass
        items.append((title, link, date))
        if len(items) >= MAX_POSTS:
            break
    return items


def render(items):
    if not items:
        return (
            '<p>Nothing at <a href="%s">The Hidden Layer</a> yet; '
            "you can subscribe there.</p>" % SUBSTACK
        )
    lines = [
        '<p>Writing at <a href="%s">The Hidden Layer</a>:</p>' % SUBSTACK,
        "<ul>",
    ]
    for title, link, date in items:
        suffix = ", %s" % date if date else ""
        lines.append(
            '  <li><a href="%s">%s</a>%s</li>'
            % (html.escape(link, quote=True), html.escape(title), suffix)
        )
    lines.append("</ul>")
    return "\n".join(lines)


def main():
    try:
        items = fetch_items()
    except Exception as exc:  # keep the page as-is on any feed failure
        print("feed pull failed, leaving index.html unchanged: %s" % exc)
        return 0
    with open("index.html", encoding="utf-8") as fh:
        page = fh.read()
    block = "<!-- POSTS:START -->\n%s\n<!-- POSTS:END -->" % render(items)
    new_page, count = re.subn(
        r"<!-- POSTS:START -->.*?<!-- POSTS:END -->", block, page, flags=re.S
    )
    if count != 1:
        print("POSTS markers not found exactly once; aborting", file=sys.stderr)
        return 1
    if new_page != page:
        with open("index.html", "w", encoding="utf-8") as fh:
            fh.write(new_page)
        print("index.html updated with %d post(s)" % len(items))
    else:
        print("no change")
    return 0


if __name__ == "__main__":
    sys.exit(main())
