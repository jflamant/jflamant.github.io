#!/usr/bin/env python3
"""Check the links and images of the built website, and print a report in Markdown.

Usage: python3 bin/check_links.py _site
"""
import concurrent.futures
import html
import json
import re
import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from update_site import add_seen, read_seen

SITE_URL = "https://jflamant.github.io"
PAUSE = 0.5  # seconds between two requests to the same server


def read_links(site):
    """Dictionary: address -> pages where it appears."""
    links = {}
    for file in sorted(site.rglob("*.html")):
        page = "/" + str(file.relative_to(site)).replace("index.html", "")
        text = re.sub(r"<script[^>]*>.*?</script>", "", file.read_text(encoding="utf-8"), flags=re.S)
        for address in re.findall(r"""\s(?:href|src|srcset)=["']?([^"'\s>]+)""", text):
            address = urllib.parse.urljoin(SITE_URL + page, html.unescape(address)).split("#")[0]
            if address.startswith("http"):
                links.setdefault(address, set()).add(page)
    return links


def is_in_site(address, site):
    if not address.startswith(SITE_URL + "/"):
        return False
    path = site / urllib.parse.unquote(urllib.parse.urlsplit(address).path).lstrip("/")
    return path.is_file() or (path / "index.html").is_file()


def fetch(address):
    address = urllib.parse.quote(address, safe=":/?#[]@!$&'()*+,;=%~")
    request = urllib.request.Request(address, headers={"User-Agent": "Mozilla/5.0 (compatible; link check)"})
    with urllib.request.urlopen(request, timeout=20) as answer:
        return answer.read(100_000)


def check(address):
    """Returns "ok", "broken" or the reason why there is no answer."""
    doi = re.match(r"https?://(?:dx\.)?doi\.org/(.+)", address)
    hal = re.match(r"https?://(?:hal\.science|theses\.hal\.science)/((?:hal|tel)-\d+)", address)
    if doi:  # ask the DOI registry: many publishers refuse robots
        address = "https://doi.org/api/handles/" + doi[1]
    if hal:  # HAL gives robots the same page whether the record exists or not
        address = f"https://api.archives-ouvertes.fr/search/?q=halId_s:{hal[1]}&rows=0&wt=json"
    try:
        answer = fetch(address)
        if hal and json.loads(answer)["response"]["numFound"] == 0:
            return "broken"
        return "ok"
    except urllib.error.HTTPError as error:
        if error.code in (404, 410):
            return "broken"
        return "ok" if error.code < 500 else f"error {error.code}"  # 403, 429...: the server refuses robots
    except (OSError, ValueError) as error:
        reason = getattr(error, "reason", error)
        return "broken" if isinstance(reason, socket.gaierror) else str(reason) or "no answer"


def check_server(addresses):
    """Check the links of one server one after the other, with a second try for the failures."""
    results = {}
    for address in addresses:
        results[address] = check(address)
        time.sleep(PAUSE)
        if results[address] != "ok":
            time.sleep(5)
            results[address] = check(address)
    return results


def main():
    site = Path(sys.argv[1])
    links = read_links(site)
    servers = {}
    for address in sorted(links):
        if not is_in_site(address, site):
            servers.setdefault(urllib.parse.urlsplit(address).netloc, []).append(address)
    results = {}
    with concurrent.futures.ThreadPoolExecutor(16) as pool:
        for part in pool.map(check_server, servers.values()):
            results.update(part)

    broken = [a for a in sorted(results) if results[a] == "broken"]
    no_answer = [a for a in sorted(results) if results[a] not in ("ok", "broken")]
    seen = read_seen()
    print(f"## Links and images\n\n{len(links)} addresses checked.\n")
    for title, addresses in (("Broken", broken), ("No answer this time", no_answer)):
        if addresses:
            print(f"### {title}\n")
            for address in addresses:
                pages = sorted(links[address])
                more = f" and {len(pages) - 1} more" if len(pages) > 1 else ""
                reason = "" if address in broken else f" ({results[address]})"
                print(f"- {address}{reason}, on `{pages[0]}`{more}")
            print()
    for address in broken:  # a new broken link is enough to open a pull request
        if f"link:{address}" not in seen:
            add_seen(f"link:{address}", "broken link")


if __name__ == "__main__":
    main()
