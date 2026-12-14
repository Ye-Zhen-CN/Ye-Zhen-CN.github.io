import html
import json
import os
import re
import urllib.request
from datetime import datetime, timezone

SCHOLAR_ID = os.environ["GOOGLE_SCHOLAR_ID"]
URL = (
    f"https://scholar.google.com/citations?user={SCHOLAR_ID}"
    "&hl=en&cstart=0&pagesize=100"
)
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}


def clean(value: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", value)).strip()


def main() -> None:
    request = urllib.request.Request(URL, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=30) as response:
        page = response.read().decode("utf-8", errors="replace")

    name_match = re.search(r'<div id="gsc_prf_in">(.*?)</div>', page, re.S)
    name = clean(name_match.group(1)) if name_match else ""

    citedby_match = re.search(r'<td class="gsc_rsb_std">(\d+)</td>', page)
    citedby = int(citedby_match.group(1)) if citedby_match else 0

    publications = {}
    for row in re.findall(r'<tr class="gsc_a_tr">(.*?)</tr>', page, re.S):
        id_match = re.search(r"citation_for_view=([^\"&]+)", row)
        if not id_match:
            continue

        title_match = re.search(
            r'<a[^>]*class="gsc_a_at"[^>]*>(.*?)</a>', row, re.S
        )
        link_match = re.search(
            r'<a[^>]*class="gsc_a_at"[^>]*href="([^"]*)"', row, re.S
        )
        gray = re.findall(r'<div class="gs_gray">(.*?)</div>', row, re.S)
        year_match = re.search(
            r'<span class="gsc_a_h[^"]*">(.*?)</span>', row, re.S
        )
        cites_match = re.search(
            r'<a[^>]*class="gsc_a_ac[^"]*"[^>]*>(.*?)</a>', row, re.S
        )

        pub_id = html.unescape(id_match.group(1))
        cites_text = clean(cites_match.group(1)) if cites_match else ""
        publications[pub_id] = {
            "author_pub_id": pub_id,
            "title": clean(title_match.group(1)) if title_match else "",
            "authors": clean(gray[0]) if gray else "",
            "venue": clean(gray[1]) if len(gray) > 1 else "",
            "pub_year": clean(year_match.group(1)) if year_match else "",
            "num_citations": int(cites_text) if cites_text.isdigit() else 0,
            "pub_url": (
                "https://scholar.google.com" + html.unescape(link_match.group(1))
                if link_match
                else ""
            ),
        }

    if not publications:
        raise SystemExit(
            "No publications parsed. Google Scholar may have blocked this request."
        )

    data = {
        "name": name,
        "citedby": citedby,
        "updated": datetime.now(timezone.utc).isoformat(),
        "publications": publications,
    }

    os.makedirs("results", exist_ok=True)
    with open("results/gs_data.json", "w", encoding="utf-8") as outfile:
        json.dump(data, outfile, ensure_ascii=False, indent=2)

    shieldsio_data = {
        "schemaVersion": 1,
        "label": "citations",
        "message": str(citedby),
    }
    with open("results/gs_data_shieldsio.json", "w", encoding="utf-8") as outfile:
        json.dump(shieldsio_data, outfile, ensure_ascii=False)


if __name__ == "__main__":
    main()
