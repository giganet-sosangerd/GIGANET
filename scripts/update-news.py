
import json
import hashlib
import re
import html
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SOURCES_FILE = ROOT / "news-sources.json"
DATA_FILE = ROOT / "news-data.json"
MAX_ITEMS = 60


class HTMLTextParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


def clean_text(value):
    if not value:
        return ""

    value = html.unescape(value)
    parser = HTMLTextParser()

    try:
        parser.feed(value)
        value = " ".join(parser.parts)
    except Exception:
        pass

    value = re.sub(r"\s+", " ", value).strip()
    return value


def get_text(element, names):
    for name in names:
        node = element.find(name)
        if node is not None and node.text:
            return node.text.strip()

    return ""


def get_entry_link(entry):
    link = get_text(entry, ["link"])

    if link:
        return link

    for node in entry.findall("{*}link"):
        href = node.attrib.get("href", "")
        rel = node.attrib.get("rel", "alternate")

        if href and rel == "alternate":
            return href

    return ""


def parse_feed(xml_data):
    root = ET.fromstring(xml_data)
    entries = []

    for entry in root.findall(".//item"):
        entries.append(entry)

    if not entries:
        entries = root.findall(".//{*}entry")

    return entries


def fetch_feed(url):
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "GIGANET-NewsBot/1.0"
        }
    )

    with urllib.request.urlopen(request, timeout=20) as response:
        return response.read()


def main():
    with open(SOURCES_FILE, "r", encoding="utf-8") as file:
        source_config = json.load(file)

    with open(DATA_FILE, "r", encoding="utf-8") as file:
        current_data = json.load(file)

    existing_items = current_data.get("items", [])
    items_by_id = {
        item.get("id"): item
        for item in existing_items
        if item.get("id")
    }

    for source in source_config.get("sources", []):
        if not source.get("enabled", False):
            continue

        try:
            xml_data = fetch_feed(source["feed"])
            entries = parse_feed(xml_data)

            for entry in entries:
                title = clean_text(
                    get_text(entry, ["title", "{*}title"])
                )

                link = get_entry_link(entry)

                if not title or not link:
                    continue

                unique_id = hashlib.sha256(
                    link.encode("utf-8")
                ).hexdigest()[:20]

                summary = get_text(
                    entry,
                    [
                        "description",
                        "{*}summary",
                        "{*}encoded"
                    ]
                )

                summary = clean_text(summary)

                if len(summary) > 400:
                    summary = summary[:397] + "..."

                published = get_text(
                    entry,
                    [
                        "pubDate",
                        "{*}published",
                        "{*}updated"
                    ]
                )

                items_by_id[unique_id] = {
                    "id": unique_id,
                    "title": title,
                    "summary": summary,
                    "source": source["name"],
                    "category": source.get(
                        "category", "technology"
                    ),
                    "language": source.get(
                        "language", "en"
                    ),
                    "published": published
                }

        except Exception as error:
            print(
                "Feed error:",
                source.get("name", "Unknown"),
                str(error)
            )

    items = list(items_by_id.values())

    items = items[-MAX_ITEMS:]

    output = {
        "version": 1,
        "updatedAt": datetime.now(
            timezone.utc
        ).isoformat(),
        "items": items
    }

    with open(DATA_FILE, "w", encoding="utf-8") as file:
        json.dump(
            output,
            file,
            ensure_ascii=False,
            indent=2
        )

    print("News items:", len(items))


if __name__ == "__main__":
    main()
