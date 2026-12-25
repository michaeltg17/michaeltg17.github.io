#!/usr/bin/env python3
import json
import os
import re
import sys
import urllib.error
import urllib.request

ENTRY_RE = re.compile(
    r'<li><a href="https://github\.com/[^"]+"[^>]*>[^<]+</a> (?P<stars>[\d,]+)&#11088;</li>'
)
API_URL = "https://api.github.com/repos/{}"


def fetch_stars(repo):
    request = urllib.request.Request(
        API_URL.format(repo),
        headers={"User-Agent": "michaeltg17-cv", "Accept": "application/vnd.github+json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return int(json.load(response)["stargazers_count"])
    except (urllib.error.URLError, KeyError, ValueError):
        return None


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    root = os.path.dirname(os.path.abspath(__file__))
    html_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(root, "index.html")

    if not os.path.isfile(html_path):
        print(f"FAIL: HTML not found: {html_path}")
        sys.exit(1)

    with open(html_path, encoding="utf-8", newline="") as handle:
        html = handle.read()

    matches = list(ENTRY_RE.finditer(html))
    if not matches:
        print("FAIL: no opensource contribution entries found. Check the <li> markup in index.html.")
        sys.exit(1)

    entries = []
    failures = []
    for match in matches:
        line = match.group(0)
        repo = re.search(r'href="https://github\.com/([^"]+)"', line).group(1)
        old_stars = int(match.group("stars").replace(",", ""))
        stars = fetch_stars(repo)
        if stars is None:
            failures.append(repo)
            stars = old_stars
        if stars != old_stars:
            print(f"{repo}: {old_stars:,} -> {stars:,}")
        offset = match.start("stars") - match.start(0)
        new_line = line[:offset] + f"{stars:,}" + line[offset + len(match.group("stars")):]
        entries.append((stars, new_line))

    entries.sort(key=lambda entry: -entry[0])
    newline = "\r\n" if "\r\n" in html else "\n"
    start, end = matches[0].start(), matches[-1].end()
    body = (newline + "      ").join(entry[1] for entry in entries)
    updated = html[:start] + body + html[end:]

    if updated != html:
        with open(html_path, "w", encoding="utf-8", newline="") as handle:
            handle.write(updated)

    if failures:
        print("WARN: could not reach GitHub API for: " + ", ".join(failures))
    print(f"Updated star counts for {len(entries)} repositories in {os.path.basename(html_path)}.")


if __name__ == "__main__":
    main()
