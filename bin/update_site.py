#!/usr/bin/env python3
"""Look for new publications and prepare the changes to the website.

Reads HAL and OpenAlex, compares them with _bibliography/papers.bib, then
  - adds a BibTeX entry for each new paper, and a draft news item if it is recent,
  - turns a working paper into an article once it is published,
  - fills in the missing DOI, HAL and arXiv links,
  - prints a report in Markdown, with the cases that need a human decision.

Nothing is put online: .github/workflows/update.yml opens a pull request with the changes.

Usage: python3 bin/update_site.py > report.md
"""
import datetime
import html
import json
import os
import re
import sys
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

ORCID = "0000-0001-9994-173X"
HAL_ID = "julien-flamant"
MY_NAME = "Flamant"
NEWS_DAYS = 180  # no news item for a paper older than this

ROOT = Path(__file__).resolve().parents[1]
BIB = ROOT / "_bibliography" / "papers.bib"
NEWS = ROOT / "_news"
SEEN = ROOT / "bin" / "update_seen.txt"
TODAY = datetime.date.today()

LINKS = {"doi": "https://doi.org/", "hal": "https://hal.science/", "arxiv": "https://arxiv.org/abs/"}
ACCENTS = {"\u0300": "`", "\u0301": "'", "\u0302": "^", "\u0303": "~", "\u0308": '"', "\u030c": "v ", "\u0327": "c "}


# --- Text ---------------------------------------------------------------------

def simplify(text):
    """Lower case, without LaTeX, accents and punctuation, to compare titles and names."""
    text = re.sub(r"\\[`'^\"~=.]|\\[a-zA-Z]+\s*|[{}]", "", text)
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[\W_]+", " ", text).strip().lower()


def clean(text):
    """Plain text on one line, from a title or an abstract that may contain HTML."""
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", text or "")).split())


def clean_abstract(text):
    return re.sub(r"^(Abstract|Résumé)\b[\s:.]+(?=[A-Z])", "", clean(text))


def to_bibtex(text):
    """Write accents and special characters as in papers.bib, e.g. é as {\\'e}."""
    out = ""
    for c in text.replace("{", "").replace("}", ""):
        parts = unicodedata.normalize("NFD", c)
        if len(parts) == 2 and parts[1] in ACCENTS:
            out += "{\\" + ACCENTS[parts[1]] + parts[0] + "}"
        else:
            out += "\\" + c if c in "&%" else c
    return out


# --- The two sources ------------------------------------------------------------

def get_json(url):
    request = urllib.request.Request(url, headers={"User-Agent": "monthly website update"})
    with urllib.request.urlopen(request, timeout=60) as answer:
        return json.load(answer)


def hal_works():
    fields = ("halId_s,docType_s,title_s,authFullName_s,authFirstName_s,authLastName_s,producedDate_s,doiId_s,arxivId_s,"
              "journalTitle_s,conferenceTitle_s,volume_s,issue_s,page_s,proceedings_s,language_s,en_abstract_s,abstract_s")
    query = {"q": f"authIdHal_s:{HAL_ID}", "fl": fields, "rows": 200, "sort": "producedDate_tdate desc", "wt": "json"}
    records = get_json("https://api.archives-ouvertes.fr/search/?" + urllib.parse.urlencode(query))["response"]["docs"]
    types = {"ART": "article", "COMM": "inproceedings", "UNDEFINED": "preprint", "PREPRINT": "preprint"}
    works = []
    for r in records:
        first_names, last_names = r.get("authFirstName_s", []), r.get("authLastName_s", [])
        authors = [f"{last}, {first}" for last, first in zip(last_names, first_names)]
        work = {
            "type": types.get(r["docType_s"]),
            "title": clean(r["title_s"][0]),
            "authors": authors if len(first_names) == len(last_names) else r["authFullName_s"],
            "date": r.get("producedDate_s", ""),
            "venue": clean(r.get("journalTitle_s") or r.get("conferenceTitle_s")),
            "volume": r.get("volume_s"),
            "number": (r.get("issue_s") or [None])[0],
            "pages": r.get("page_s"),
            "doi": r.get("doiId_s"),
            "hal": r["halId_s"],
            "arxiv": r.get("arxivId_s"),
            "abstract": clean_abstract((r.get("en_abstract_s") or r.get("abstract_s") or [""])[0]),
        }
        if not work["type"]:
            work["why_not"] = f"HAL type {r['docType_s']}"
        if work["type"] == "inproceedings":
            gretsi = re.search("gretsi|francophone", work["venue"], re.I)
            if gretsi or r["language_s"][0] == "fr":
                work["type"] = "inproceedingsfr"
            if r.get("proceedings_s") != "1" and not gretsi:
                work["why_not"] = "talk without proceedings, according to HAL"
        works.append(work)
    return works


def openalex_works():
    query = {"filter": f"authorships.author.orcid:{ORCID}", "sort": "publication_date:desc", "per-page": 100}
    if os.environ.get("OPENALEX_API_KEY"):
        query["api_key"] = os.environ["OPENALEX_API_KEY"]
    records = get_json("https://api.openalex.org/works?" + urllib.parse.urlencode(query))["results"]
    types = {"article": "article", "conference-paper": "inproceedings", "preprint": "preprint"}
    works = []
    for r in records:
        source = (r.get("primary_location") or {}).get("source") or {}
        biblio = r.get("biblio") or {}
        words = [(i, word) for word, places in (r.get("abstract_inverted_index") or {}).items() for i in places]
        urls = " ".join(str(place.get("landing_page_url")) for place in r.get("locations") or [])
        hal = re.search(r"\b((?:hal|tel)-\d{8})", urls)
        arxiv = re.search(r"arxiv\.org/abs/(\d{4}\.\d{4,5})", urls) or re.search(r"arxiv\.(\d{4}\.\d{4,5})", r["doi"] or "")
        work = {
            "type": types.get(r["type"]),
            "title": clean(r["title"]),
            "authors": [a["author"]["display_name"] for a in r["authorships"]],
            "date": r["publication_date"] or "",
            "venue": clean(source.get("display_name")) if source.get("type") in ("journal", "conference") else "",
            "volume": biblio.get("volume"),
            "number": biblio.get("issue"),
            "pages": "-".join(p for p in (biblio.get("first_page"), biblio.get("last_page")) if p),
            "doi": (r["doi"] or "").replace("https://doi.org/", ""),
            "hal": hal and hal[1],
            "arxiv": arxiv and arxiv[1],
            "abstract": clean_abstract(" ".join(word for _, word in sorted(words))),
        }
        if not work["type"]:
            work["why_not"] = r["type"].replace("-", " ")
        works.append(work)
    return works


def merge(works):
    """One record per paper: the first one found (HAL), completed by the others."""
    merged = []
    for work in works:
        if (work["doi"] or "").lower().startswith("10.48550/"):  # DOI of the arXiv version
            work["doi"] = None
        same = find(work, merged)
        if not same:
            merged.append(work)
            continue
        if same["type"] == "preprint" and work["type"] not in ("preprint", None):  # published since
            same.update({k: work[k] for k in ("type", "date", "venue", "volume", "number", "pages")})
        if work["type"] == "inproceedings" and work["doi"]:  # it does have proceedings
            same.pop("why_not", None)
        if work.get("why_not") == "conference abstract":
            same["why_not"] = work["why_not"]
        for field, value in work.items():
            if field != "why_not" and not same.get(field):
                same[field] = value
    return merged


def find(work, records):
    """The record of the same paper: same DOI, HAL or arXiv identifier, or same title."""
    for field in ("doi", "hal", "arxiv"):
        for r in records:
            if work.get(field) and r.get(field) and work[field].lower() == r[field].lower():
                return r
    for r in records:
        if simplify(work["title"]).replace(" ", "") == simplify(r["title"]).replace(" ", ""):
            # a conference paper and its journal version may have the same title, but not the same DOI
            two_papers = work.get("doi") and r.get("doi") and "preprint" not in (work["type"], r["type"])
            if not two_papers:
                return r


# --- papers.bib -----------------------------------------------------------------

def field_span(raw, name):
    """Position of the value of a field in a BibTeX entry, with its braces or quotes."""
    match = re.search(rf"^\s*{name}\s*=\s*", raw, re.I | re.M)
    if not match:
        return None
    start = match.end()
    if raw[start] == "{":
        return start, closing_brace(raw, start)
    if raw[start] == '"':
        return start, raw.index('"', start + 1) + 1
    return start, re.compile(r"\s*[,\n}]").search(raw, start).start()


def closing_brace(text, start):
    depth = 0
    for i in range(start, len(text)):
        depth += {"{": 1, "}": -1}.get(text[i], 0)
        if depth == 0:
            return i + 1
    raise ValueError(f"missing closing brace after: {text[start:start + 60]}")


def get_field(raw, name):
    span = field_span(raw, name)
    return raw[slice(*span)].strip('{}" ') if span else ""


def set_field(raw, name, value):
    """Change the value of a field, or add the field on the second line of the entry."""
    span = field_span(raw, name)
    if span:
        return raw[:span[0]] + "{" + value + "}" + raw[span[1]:]
    first_line = raw.index(",") + 1
    return raw[:first_line] + f"\n  {name}={{{value}}}," + raw[first_line:]


def read_bib(text):
    entries = []
    for match in re.finditer(r"^@(\w+)\{([^,\s]+)", text, re.M):
        raw = text[match.start():closing_brace(text, match.start(1) + len(match[1]))]
        entry = {name: get_field(raw, name) for name in ("title", "author", "doi", "hal", "arxiv", "abbr", "year")}
        entry["venue"] = get_field(raw, "journal") or get_field(raw, "booktitle")
        entries.append(dict(entry, type=match[1].lower(), key=match[2], raw=raw))
    return entries


def find_label(work, entries):
    """Short label: the one used in papers.bib for this journal or conference, or a general word."""
    if work["type"] == "preprint":
        return "preprint"
    venue = simplify(work["venue"]).removeprefix("the ")
    for e in entries:
        if e["abbr"] and (simplify(e["venue"]).removeprefix("the ") == venue or f" {simplify(e['abbr'])} " in f" {venue} "):
            return e["abbr"]
    if len(work["venue"]) <= 12:
        return work["venue"]
    return "journal" if work["type"] == "article" else "conference"


def describe_label(raw):
    label = get_field(raw, "abbr")
    return f"**label: {label}, please choose a better one**" if label in ("journal", "conference") else f"label: {label}"


def known_authors(entries):
    """Names as written in papers.bib, to split "Nicolas Le Bihan" at the right place."""
    names = {}
    for e in entries:
        for name in re.split(r"\s+and\s+", e["author"]):
            last, comma, first = name.partition(",")
            if comma:
                names[simplify(f"{first} {last}")] = " ".join(name.split())
    return names


def format_author(name, known):
    last, comma, first = name.partition(", ")
    if not comma:  # OpenAlex gives "First Last"
        first, _, last = name.rpartition(" ")
    return known.get(simplify(f"{first} {last}")) or to_bibtex(f"{last}, {first}")


def published_fields(work, entries):
    """The fields that change when a working paper is published."""
    date = work["date"].split("-")
    month = datetime.date(2000, int(date[1]), 1).strftime("%b") if len(date) > 1 else ""
    fields = {
        "journal" if work["type"] == "article" else "booktitle": to_bibtex(work["venue"]),
        "volume": work["volume"],
        "number": work["number"],
        "pages": re.sub(r"\s*[-–]+\s*", "--", work["pages"] or ""),
        "year": date[0],
        "month": month,
        "doi": work["doi"],
        "abbr": find_label(work, entries),
    }
    return {name: value for name, value in fields.items() if value}


def new_entry(work, entries):
    """BibTeX entry with a key such as flamant2026singleshot, and the text of the entry."""
    authors = [format_author(name, known_authors(entries)) for name in work["authors"]]
    first_author = simplify(authors[0].split(",")[0]).replace(" ", "")
    first_word = next((w for w in simplify(work["title"]).split() if len(w) > 3), "paper")
    key = f"{first_author}{work['date'][:4]}{first_word}"
    while key in [e["key"] for e in entries]:
        key += "b"
    fields = {"title": to_bibtex(work["title"]), "author": " and ".join(authors)}
    fields.update(published_fields(work, entries))
    fields.update(hal=work["hal"], arxiv=work["arxiv"], abstract=to_bibtex(work["abstract"]), bibtex_show="true")
    lines = [f"  {name}={{{value}}}" for name, value in fields.items() if value]
    return key, f"@{work['type']}{{{key},\n" + ",\n".join(lines) + "\n}\n"


# --- Decisions --------------------------------------------------------------------

def identifier(work):
    for field in ("doi", "hal", "arxiv"):
        if work.get(field):
            return f"{field}:{work[field].lower()}"
    return "title:" + simplify(work["title"]).replace(" ", "-")


def why_not(work, entries):
    """Reason not to add a paper automatically, or None."""
    if work.get("why_not"):
        return work["why_not"]
    if not (work["doi"] or work["hal"] or work["arxiv"]):
        return "no DOI, HAL or arXiv identifier"
    if not work["date"]:
        return "no date"
    if work["type"] != "preprint" and not work["venue"]:
        return "journal or conference unknown"
    words = {w for w in simplify(work["title"]).split() if len(w) > 3}
    for e in entries:
        if work["hal"] and e["hal"]:  # two HAL records, so two papers
            continue
        others = {w for w in simplify(e["title"]).split() if len(w) > 3}
        if len(words & others) >= 2 / 3 * min(len(words), len(others)) and abs(int(e["year"]) - int(work["date"][:4])) <= 1:
            return f"title close to `{e['key']}`, maybe the same paper"


def read_seen():
    """Cases already reported: one identifier per line, followed by a comment."""
    lines = SEEN.read_text(encoding="utf-8").splitlines() if SEEN.exists() else []
    return {line.split("  #")[0].strip() for line in lines if not line.startswith("#")}


def add_seen(name, comment):
    with SEEN.open("a", encoding="utf-8") as file:
        file.write(f"{name}  # {comment}\n")


def write_news(work):
    """Draft a news item. Returns its path, or None for an old paper."""
    date = (work["date"] + "-01-01")[:10]  # HAL may give the year only, or the year and the month
    date = min(datetime.date.fromisoformat(date), TODAY)
    if (TODAY - date).days > NEWS_DAYS:
        return None
    field = next(f for f in ("doi", "hal", "arxiv") if work[f])
    title = re.sub(r"[{}\[\]]", "", work["title"])
    text = {
        "preprint": "New preprint out! Check out",
        "article": f"New paper published in {work['venue']}! Check out",
    }.get(work["type"], f"New conference paper ({work['venue']})! Check out")
    text += f' ["{title}"]({LINKS[field]}{work[field]})'
    if work["type"] == "preprint":
        text += f", available on {'HAL' if field == 'hal' else 'arXiv'}" if field != "doi" else ""
    names = [" ".join(reversed(name.split(", "))) for name in work["authors"] if MY_NAME not in name]
    if 0 < len(names) <= 5:
        text += ", with " + " and ".join(filter(None, [", ".join(names[:-1]), names[-1]]))
    path = NEWS / f"{date}.md"
    while path.exists():
        path = path.with_name(path.stem + "b.md")
    path.write_text(f"---\nlayout: post\ndate: {date}\ninline: true\n---\n{text}.\n", encoding="utf-8")
    return path.relative_to(ROOT)


def describe_news(path):
    return f"news: `{path}`" if path else "no news item (old paper)"


# --- Main ---------------------------------------------------------------------------

def main():
    works, report, failed = [], {}, []
    for name, source in (("HAL", hal_works), ("OpenAlex", openalex_works)):
        try:
            works += source()
        except (OSError, ValueError) as error:
            failed.append(f"- {name} did not answer ({error}). The next run will catch up.")
    if len(failed) == 2:
        sys.exit("\n".join(failed))
    report["Sources"] = failed

    text = BIB.read_text(encoding="utf-8")
    entries = read_bib(text)
    seen = read_seen()
    new, new_entries, published, links, to_check = [], [], [], [], []

    for work in merge(works):
        name = identifier(work)
        entry = find(work, entries)
        if entry:
            raw = entry["raw"]
            is_published = work["type"] in ("article", "inproceedings", "inproceedingsfr") and work["venue"] and not work.get("why_not")
            if entry["type"] in ("preprint", "techreport") and is_published and name not in seen:
                raw = re.sub(r"^@\w+", "@" + work["type"], raw)
                for field, value in published_fields(work, entries).items():
                    raw = set_field(raw, field, value)
                news = write_news(work)
                published.append(f"- `{entry['key']}`, in {work['venue']}: {describe_label(raw)}, " + describe_news(news))
            for field in LINKS:
                if work[field] and not get_field(raw, field):
                    raw = set_field(raw, field, work[field])
                    links.append(f"- `{entry['key']}`: {field} [{work[field]}]({LINKS[field]}{work[field]})")
            doi = get_field(raw, "doi")
            if work["doi"] and work["doi"].lower() != doi.lower() and f"other-{name}" not in seen:
                to_check.append(f"- `{entry['key']}` has the DOI {doi}, but HAL or OpenAlex has {work['doi']}")
                add_seen(f"other-{name}", f"not the DOI of {entry['key']}")
            text = text.replace(entry["raw"], raw)
        elif name not in seen:
            link = next((f"{LINKS[f]}{work[f]}" for f in LINKS if work[f]), None)
            title = f"[{work['title']}]({link})" if link else work["title"]
            reason = why_not(work, entries)
            if reason:
                to_check.append(f"- {title}, {work['date'][:4]}: {reason}")
                add_seen(name, f"{work['title']} ({reason})")
                continue
            key, raw = new_entry(work, entries)
            new_entries.append(raw)
            new.append(f"- {title}: `{key}`, {work['type']}, {describe_label(raw)}, " + describe_news(write_news(work)))

    if new_entries:  # at the top of the file
        text = text.replace("@", "\n".join(new_entries) + "\n@", 1)
    BIB.write_text(text, encoding="utf-8")
    report["New papers"] = new
    report["Working papers now published"] = published
    report["Links added"] = links
    report["To check: not added"] = to_check

    print("## Publications\n")
    for title, lines in report.items():
        if lines:
            print(f"### {title}\n\n" + "\n".join(lines) + "\n")
    if new or published:
        print("Please read the new entries and the news before merging: labels (`preprint` or `submitted`), dates, "
              "and `selected={true}` for a paper to show on the home page. To refuse a paper for good, remove its entry "
              "and its news item, and add its DOI, HAL or arXiv identifier to `bin/update_seen.txt`.\n")
    if to_check:
        print("Cases to check are now listed in `bin/update_seen.txt`, and will not be reported again after merging.\n")
    if not any(report.values()):
        print("Nothing new.\n")


if __name__ == "__main__":
    main()
