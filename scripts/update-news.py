
import hashlib
import html
import json
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCES_FILE = ROOT / "news-sources.json"
DATA_FILE = ROOT / "news-data.json"

MAX_ITEMS = 100
MAX_TRANSLATIONS_PER_RUN = 5
REQUEST_TIMEOUT = 25
USER_AGENT = "GIGANET-NewsBot/2.0"


class HTMLTextParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


def clean_text(value):
    if not value:
        return ""

    value = html.unescape(str(value))
    parser = HTMLTextParser()

    try:
        parser.feed(value)
        value = " ".join(parser.parts)
    except Exception:
        pass

    return re.sub(r"\s+", " ", value).strip()


def child_text(element, names):
    for name in names:
        node = element.find(name)
        if node is not None:
            value = "".join(node.itertext()).strip()
            if value:
                return value
    return ""


def get_entry_link(entry):
    link = child_text(entry, ["link", "{*}link"])

    if link:
        return link

    for node in entry.findall("{*}link"):
        href = node.attrib.get("href", "").strip()
        rel = node.attrib.get("rel", "alternate")

        if href and rel in ("alternate", ""):
            return href

    guid = child_text(entry, ["guid", "{*}id"])

    if guid.startswith(("http://", "https://")):
        return guid

    return ""


def parse_feed(xml_data):
    root = ET.fromstring(xml_data)

    entries = root.findall(".//item")

    if not entries:
        entries = root.findall(".//{*}entry")

    return entries


def fetch_feed(url):
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml, */*",
        },
    )

    with urllib.request.urlopen(
        request,
        timeout=REQUEST_TIMEOUT
    ) as response:
        return response.read()


def normalize_url(url):
    try:
        parts = urllib.parse.urlsplit(url.strip())

        query = urllib.parse.parse_qsl(
            parts.query,
            keep_blank_values=True
        )

        tracking = (
            "utm_", "fbclid", "gclid",
            "mc_cid", "mc_eid"
        )

        query = [
            (key, value)
            for key, value in query
            if not key.lower().startswith(tracking)
        ]

        clean_query = urllib.parse.urlencode(
            sorted(query)
        )

        return urllib.parse.urlunsplit((
            parts.scheme.lower(),
            parts.netloc.lower(),
            parts.path.rstrip("/"),
            clean_query,
            ""
        ))

    except Exception:
        return url.strip()


def make_id(link, title):
    identity = (
        normalize_url(link)
        if link
        else title.casefold().strip()
    )

    return hashlib.sha256(
        identity.encode("utf-8")
    ).hexdigest()[:20]


def parse_published(value):
    if not value:
        return ""

    try:
        parsed = parsedate_to_datetime(value)

        if parsed.tzinfo is None:
            parsed = parsed.replace(
                tzinfo=timezone.utc
            )

        return parsed.astimezone(
            timezone.utc
        ).isoformat()

    except Exception:
        pass

    try:
        parsed = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )

        if parsed.tzinfo is None:
            parsed = parsed.replace(
                tzinfo=timezone.utc
            )

        return parsed.astimezone(
            timezone.utc
        ).isoformat()

    except Exception:
        return value.strip()


def translate_to_persian(value):
    value = clean_text(value)

    if not value:
        return ""

    # Primary provider: Google Translate's public web endpoint.
    query = urllib.parse.urlencode({
        "client": "gtx",
        "sl": "auto",
        "tl": "fa",
        "dt": "t",
        "q": value
    })
    url = "https://translate.googleapis.com/translate_a/single?" + query
    google_error = None

    for attempt in range(2):
        try:
            time.sleep(3)
            request = urllib.request.Request(
                url,
                headers={
                    "User-Agent": USER_AGENT,
                    "Accept": "application/json,text/plain,*/*",
                    "Referer": "https://translate.google.com/",
                }
            )
            with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT) as response:
                payload = json.loads(response.read().decode("utf-8"))

            translated = "".join(
                part[0]
                for part in payload[0]
                if part and part[0]
            )
            translated = clean_text(translated)
            if translated:
                return translated

            raise ValueError("Google Translate returned an empty result")

        except Exception as error:
            google_error = error
            if attempt == 0:
                time.sleep(8)

    # Fallback provider: MyMemory's public translation endpoint.
    # No API key is required; daily limits may apply.
    try:
        fallback_query = urllib.parse.urlencode({
            "q": value,
            "langpair": "en|fa",
        })
        fallback_url = "https://api.mymemory.translated.net/get?" + fallback_query
        request = urllib.request.Request(
            fallback_url,
            headers={"User-Agent": USER_AGENT, "Accept": "application/json"}
        )
        with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT) as response:
            payload = json.loads(response.read().decode("utf-8"))

        if payload.get("responseStatus") != 200:
            raise ValueError(
                "MyMemory response status: "
                + str(payload.get("responseStatus"))
            )

        translated = clean_text(
            payload.get("responseData", {}).get("translatedText", "")
        )
        if not translated:
            raise ValueError("MyMemory returned an empty result")

        print("Translation completed with MyMemory fallback.")
        return translated

    except Exception as fallback_error:
        raise RuntimeError(
            "Google Translate failed: "
            + str(google_error)
            + "; MyMemory fallback failed: "
            + str(fallback_error)
        )

def infer_category(title, summary, default_category):
    text = f"{title} {summary}".casefold()

    rules = {
        "ai": (
            "artificial intelligence",
            "machine learning",
            "generative ai",
            "chatgpt",
            "openai",
            "claude",
            "gemini",
            "هوش مصنوعی",
            "یادگیری ماشین",
            "چت‌جی‌پی‌تی",
            "چت جی پی تی",
        ),

        "software": (
            "software",
            "app update",
            "application",
            "windows",
            "android",
            "ios",
            "مایکروسافت",
            "نرم‌افزار",
            "اپلیکیشن",
            "ویندوز",
        ),

        "hardware": (
            "processor",
            "gpu",
            "cpu",
            "laptop",
            "smartphone",
            "chip",
            "پردازنده",
            "کارت گرافیک",
            "لپ‌تاپ",
            "گوشی",
            "تراشه",
        ),

        "education": (
            "university",
            "student",
            "education",
            "school",
            "دانشگاه",
            "دانشجو",
            "آموزش",
            "مدرسه",
            "کنکور",
        ),
    }

    for category, keywords in rules.items():
        if any(keyword in text for keyword in keywords):
            return category

    return default_category or "technology"


def load_json(path, default):
    if not path.exists():
        return default

    with path.open(
        "r",
        encoding="utf-8"
    ) as file:
        return json.load(file)


def main():
    source_config = load_json(
        SOURCES_FILE,
        {"sources": []}
    )

    current_data = load_json(
        DATA_FILE,
        {"version": 1, "items": []}
    )

    items_by_id = {
        item.get("id"): item
        for item in current_data.get("items", [])
        if item.get("id")
    }

    success_count = 0
    error_count = 0
    new_count = 0
    translation_count = 0

    for source in source_config.get("sources", []):

        if not source.get("enabled", False):
            continue

        source_name = source.get(
            "name",
            source.get("id", "Unknown source")
        )

        try:
            xml_data = fetch_feed(source["feed"])
            entries = parse_feed(xml_data)

            source_added = 0

            for entry in entries:

                title = clean_text(
                    child_text(
                        entry,
                        ["title", "{*}title"]
                    )
                )

                link = get_entry_link(entry)

                if not title:
                    continue

                summary = child_text(
                    entry,
                    [
                        "description",
                        "{*}summary",
                        "{*}content",
                        "{*}encoded",
                    ]
                )

                summary = clean_text(summary)

                if len(summary) > 500:
                    summary = (
                        summary[:497].rsplit(" ", 1)[0]
                        + "..."
                    )

                published_raw = child_text(
                    entry,
                    [
                        "pubDate",
                        "{*}published",
                        "{*}updated",
                        "{*}date",
                    ]
                )

                item_id = make_id(link, title)

                category = infer_category(
                    title,
                    summary,
                    source.get(
                        "category",
                        "technology"
                    )
                )

                language = source.get(
                    "language",
                    "unknown"
                )

                translated_title = title
                translated_summary = summary
                translation_status = "original"

                if language == "en":
                    previous_item = items_by_id.get(item_id, {})
                    previous_title = previous_item.get("translated_title", "")
                    previous_summary = previous_item.get("translated_summary", "")

                    # Reuse completed translations instead of translating the
                    # same article again on every scheduled update.
                    if (
                        previous_item.get("translation_status") == "translated"
                        and previous_title
                        and previous_summary
                    ):
                        translated_title = previous_title
                        translated_summary = previous_summary
                        translation_status = "translated"

                    # Translate a small batch per run to avoid rate limits.
                    elif translation_count < MAX_TRANSLATIONS_PER_RUN:
                        translation_count += 1
                        try:
                            translated_title = translate_to_persian(title)
                            translated_summary = translate_to_persian(summary)
                            translation_status = "translated"
                        except Exception as translation_error:
                            print(
                                f"TRANSLATION ERROR: {source_name} — {translation_error}"
                            )
                            translated_title = ""
                            translated_summary = ""
                            translation_status = "fallback"
                    else:
                        translated_title = ""
                        translated_summary = ""
                        translation_status = "pending"

                item = {
                    "id": item_id,
                    "title": title,
                    "summary": summary,
                    "translated_title": translated_title,
                    "translated_summary": translated_summary,
                    "translation_status": translation_status,
                    "source": source_name,
                    "category": category,
                    "language": language,
                    "published": parse_published(
                        published_raw
                    )
                }

                if item_id not in items_by_id:
                    new_count += 1

                items_by_id[item_id] = item
                source_added += 1

            success_count += 1

            print(
                f"OK: {source_name} — {source_added} entries"
            )

        except Exception as error:

            error_count += 1

            print(
                f"ERROR: {source_name} — {error}"
            )

    items = list(items_by_id.values())

    items.sort(
        key=lambda item: item.get(
            "published",
            ""
        ),
        reverse=True
    )

    items = items[:MAX_ITEMS]

    output = {
        "version": 1,
        "updatedAt": datetime.now(
            timezone.utc
        ).isoformat(),
        "items": items
    }

    DATA_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with DATA_FILE.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            output,
            file,
            ensure_ascii=False,
            indent=2
        )

    print("--- GIGANET News report ---")
    print("Successful sources:", success_count)
    print("Failed sources:", error_count)
    print("New items:", new_count)
    print("Saved items:", len(items))


if __name__ == "__main__":
    main()
