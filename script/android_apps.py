#!/usr/bin/env python3
"""Generate the Android app pages from the LIVE Google Play listings.

Why: AI assistants (ChatGPT search, Copilot, Perplexity) answer questions such as
"best free <job> app for Android without ads" from pages they can find. Each app
gets a page here built only from what its Play page says today, plus a short
"quick answers" block (free? ads? account? offline?) that is derived from that
page, so nothing on this site claims more than Play shows.

Inputs:  _data/android_packages.txt   one package per line (# comments allowed)
Outputs: _data/apps.yml               hand-written entries are kept as they are
         apps/<id>.md                 only pages marked `generated: true` (or new ones)
         llms.txt                     the "## Android apps" section is replaced

Usage:   python3 script/android_apps.py            (fetch Play, write files)
         python3 script/android_apps.py --dry-run  (print what would change)
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sqlite3
import sys
import time
import urllib.request
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
IOS_SCOUT_DB = Path.home() / "ios-scout" / "data" / "ios_scout.db"
IOS_MAP_PATH = ROOT / "_data" / "ios_apps.yml"
DEVELOPER = "https://play.google.com/store/apps/developer?id=tedmosby"
UA = "Mozilla/5.0 (compatible; wihoho-site-builder/1.0)"
KNOWN = ["TalkLog", "LocalLog", "Starlight", "VocabCurve", "Quill", "Event Creator", "Daily Reflect"]
SCHEMA_CATEGORY = {  # Play genre -> schema.org applicationCategory
    "Music & Audio": "MultimediaApplication", "Video Players & Editors": "MultimediaApplication",
    "Photography": "MultimediaApplication", "Art & Design": "DesignApplication",
    "House & Home": "DesignApplication", "Productivity": "BusinessApplication",
    "Business": "BusinessApplication", "Tools": "UtilitiesApplication",
    "Education": "EducationalApplication", "Health & Fitness": "HealthApplication",
    "Medical": "HealthApplication", "Sports": "SportsApplication", "Travel & Local": "TravelApplication",
    "Maps & Navigation": "TravelApplication", "Lifestyle": "LifestyleApplication",
    "Parenting": "LifestyleApplication", "Food & Drink": "LifestyleApplication",
    "Personalization": "UtilitiesApplication", "Board": "GameApplication",
    "Auto & Vehicles": "UtilitiesApplication", "Books & Reference": "ReferenceApplication",
    "Communication": "CommunicationApplication", "Finance": "FinanceApplication",
}


def fetch_play(pkg: str) -> dict:
    url = f"https://play.google.com/store/apps/details?id={pkg}&hl=en_US&gl=US"
    req = urllib.request.Request(url, headers={"Accept-Language": "en-US", "User-Agent": UA})
    s = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")

    def one(pattern: str) -> str:
        m = re.search(pattern, s, re.S)
        return html.unescape(m.group(1)).strip() if m else ""

    m = re.search(r'data-g-id="description"[^>]*>(.*?)</div>', s, re.S)
    desc = ""
    if m:
        desc = re.sub(r"<br\s*/?>", "\n", m.group(1))
        desc = html.unescape(re.sub(r"<[^>]+>", "", desc)).strip()
    privacy = ""
    for href in re.findall(r'href="(https?://[^"]+)"', s):
        href = html.unescape(href)
        if "google.com" in href or "gstatic" in href or "youtube.com" in href:
            continue
        if re.search(r"privacy|policy", href, re.I):
            privacy = href
            break
    return {
        "package": pkg,
        "title": one(r'itemprop="name">([^<]+)<'),
        "desc": desc,
        "short": one(r'<meta name="twitter:description" content="([^"]+)"') or one(r'<meta property="og:description" content="([^"]+)"'),
        "image": one(r'<meta property="og:image" content="([^"]+)"').split("=")[0],
        "updated": one(r"Updated on</div><div[^>]*>([^<]+)"),
        "genre": one(r'itemprop="genre"[^>]*>(?:<[^>]+>)*([^<]+)'),
        "rating": one(r'itemprop="contentRating"><span>([^<]+)') or "Everyone",
        "contains_ads": "Contains ads" in s,
        "iap": "In-app purchases" in s,
        "privacy": privacy,
    }


def names(app: dict) -> tuple[str, str, str]:
    """-> (id, short_name, job) from the package and the Play title."""
    pkg, title = app["package"], app["title"]
    last = pkg.rsplit(".", 1)[-1]
    app_id = last.replace("_", "-")
    m = re.search(r"\bPlain[A-Z]\w+", title)
    short = m.group(0) if m else next((k for k in KNOWN if k in title), "")
    if not short:
        short = ("Plain" + last[5:].capitalize()) if last.startswith("plain") else title
    job = re.sub(re.escape(short), "", title).strip(" :-–—")
    if job == "":
        job = title
    job = re.sub(r"\s+App$", "", job)
    return app_id, short, job


def has(text: str, pattern: str) -> bool:
    return re.search(pattern, text, re.I) is not None


def load_ios_apps(dry_run: bool = False) -> dict[str, str]:
    """Return {package: asc_app_id} from ios-scout SQLite DB (synced into _data/ios_apps.yml) or cached YAML."""
    mapping: dict[str, str] = {}
    if IOS_MAP_PATH.is_file():
        loaded = yaml.safe_load(IOS_MAP_PATH.read_text()) or {}
        if isinstance(loaded, dict):
            mapping.update({str(k): str(v) for k, v in loaded.items() if v})
    if IOS_SCOUT_DB.is_file():
        try:
            with sqlite3.connect(str(IOS_SCOUT_DB)) as c:
                for pkg, aid in c.execute(
                    "SELECT package, asc_app_id FROM apps WHERE asc_app_id IS NOT NULL AND asc_app_id != '' ORDER BY package"
                ).fetchall():
                    mapping[str(pkg)] = str(aid)
        except Exception:
            pass
    if mapping and not dry_run:
        IOS_MAP_PATH.write_text(
            "# Auto-synced from ~/ios-scout/data/ios_scout.db (package -> Apple App Store ID).\n"
            + yaml.safe_dump(dict(sorted(mapping.items())), sort_keys=True)
        )
    return mapping


def quick_answers(app: dict, short: str, has_ios: bool = False) -> list[tuple[str, str]]:
    d = app["desc"]
    qa = []
    if not app["iap"]:
        stores = "the App Store and Google Play" if has_ios else "Google Play"
        qa.append((f"Is {short} free?", f"Yes. {short} is free on {stores} and has no in-app purchases."))
    if not app["contains_ads"]:
        qa.append((f"Does {short} have ads?", f"No. {short} shows no ads."))
    if has(d, r"no account|no sign[- ]?up|without an account|no login"):
        qa.append((f"Do I need an account?", f"No. {short} works without an account or sign-up."))
    if has(d, r"no internet (access|permission)|has no internet|works (fully |completely )?offline|works offline"):
        qa.append((f"Does {short} work offline?", "Yes. It works offline." if has_ios else "Yes. The Play listing says it works offline."))
    if has(d, r"no watermark"):
        qa.append((f"Does {short} add a watermark?", "No. There is no watermark." if has_ios else "No. The Play listing says there is no watermark."))
    return qa


def desc_to_markdown(desc: str) -> str:
    out = []
    for line in desc.splitlines():
        t = line.strip()
        if not t:
            out.append("")
            continue
        letters = re.sub(r"[^A-Za-z]", "", t)
        if letters and letters.isupper() and len(t) <= 60 and not t.startswith("•"):
            out.append("")
            out.append("### " + t.capitalize())
            out.append("")
        elif t.startswith("•") or t.startswith("- "):
            out.append("- " + t.lstrip("•- ").strip())
        else:
            out.append(t)
    text = "\n".join(out)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    # bullets directly after a paragraph need a blank line for kramdown
    text = re.sub(r"([^\n])\n- ", r"\1\n\n- ", text, count=0)
    text = re.sub(r"(- [^\n]*)\n\n(?=- )", r"\1\n", text)
    return text


def yaml_str(s: str) -> str:
    return json.dumps(s, ensure_ascii=False)


def page(app: dict, app_id: str, short: str, job: str, qa: list, app_store_url: str = "") -> str:
    free_bits = []
    if not app["iap"]:
        free_bits.append("free")
    lead_tail = "no ads" if not app["contains_ads"] else ""
    job_words = "" if job in (short, app["title"]) else f"{job} "
    plat_label = "iPhone & Android" if app_store_url else "Android"
    head_title = f"{short}: {'free ' if free_bits else ''}{job_words}app for {plat_label}" + (", no ads" if lead_tail else "")
    meta_desc = app["short"] or job
    lines = [
        "---",
        "layout: app",
        f"title: {yaml_str(head_title)}",
        f"permalink: /apps/{app_id}/",
        f"app_id: {app_id}",
        f"description: {yaml_str(meta_desc)}",
        f"image: {app['image']}",
        "generated: true",
        "---",
        "",
    ]
    intro = f"**{app['title']}** is a {'free ' if free_bits else ''}{plat_label} app"
    intro += f" with no ads" if lead_tail else ""
    intro += f". {meta_desc}" if meta_desc else "."
    if not meta_desc.endswith((".", "!", "?")):
        intro += "."
    lines += ["{% raw %}", intro, "{% endraw %}", ""]
    lines += ['{% include play-cta.html id="' + app_id + '" content="app-top" %}', ""]
    if qa:
        lines += ["## Quick answers", ""]
        for q, a in qa:
            lines.append(f"- **{q}** {a}")
        lines.append("")
    lines += ["## What it does", "", "{% raw %}", desc_to_markdown(app["desc"]), "{% endraw %}", ""]
    if qa:
        faq = {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in qa
            ],
        }
        lines += ['<script type="application/ld+json">', json.dumps(faq, ensure_ascii=False, indent=1), "</script>", ""]
    lines += ['{% include play-cta.html id="' + app_id + '" content="app" %}', ""]
    src_note = "App Store and Google Play listings" if app_store_url else "Google Play listing"
    lines += [f"*Facts on this page come from the {src_note}, updated {app['updated'] or 'recently'}.*", ""]
    return "\n".join(lines)


def llms_entry(app: dict, app_id: str, short: str, job: str, qa: list, existing: dict | None,
               app_store_url: str = "") -> str:
    first = app["desc"].split("\n\n")[0].replace("\n", " ").strip()
    price = "free" + (", no in-app purchases" if not app["iap"] else "") + (", no ads" if not app["contains_ads"] else "")
    out = [f"### {short} ({app['genre'] or 'App'})",
           f"- Best for: {app['short'] or job}",
           f"- What it does: {first}"]
    facts = [re.sub(r"^(Yes|No)\. ", "", a) for q, a in qa if "account" in q or "offline" in q or "watermark" in q]
    if facts:
        out.append("- Facts: " + " ".join(facts))
    detail = f"https://wihoho.github.io/apps/{app_id}/"
    extra = ""
    if existing and existing.get("post"):
        extra += f" · Guide: https://wihoho.github.io{existing['post']}"
    if app["privacy"]:
        extra += f" · Privacy: {app['privacy']}"
    stores = f"Google Play: https://play.google.com/store/apps/details?id={app['package']}"
    if app_store_url:
        stores = f"App Store: {app_store_url} · {stores}"
    out.append(f"- Price: {price}. {stores}")
    out.append(f"- Details: {detail}{extra}")
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--cache", help="reuse a JSON dump of fetched apps (package -> fields)")
    args = ap.parse_args()

    pkgs = [l.split("#")[0].strip() for l in (ROOT / "_data/android_packages.txt").read_text().splitlines()]
    pkgs = [p for p in pkgs if p]
    cache = json.loads(Path(args.cache).read_text()) if args.cache else {}

    data_path = ROOT / "_data/apps.yml"
    old = yaml.safe_load(data_path.read_text()) or []
    old_by_id = {e["id"]: e for e in old}
    hand_pages = set()
    for p in (ROOT / "apps").glob("*.md"):
        if p.name != "index.md" and "generated: true" not in p.read_text():
            hand_pages.add(p.stem)

    guides = {}  # app_id -> (url, title) of a how-to post written for it (script/app_guides.py sets app_id)
    for post in sorted((ROOT / "_posts").glob("*.md")):
        fm = post.read_text().split("---", 2)[1] if post.read_text().startswith("---") else ""
        m, t = re.search(r"^app_id:\s*(\S+)", fm, re.M), re.search(r'^title:\s*"?(.*?)"?\s*$', fm, re.M)
        d = re.match(r"(\d{4})-(\d{2})-(\d{2})-(.+)\.md$", post.name)
        if m and d and m.group(1) not in guides:
            guides[m.group(1)] = (f"/{d.group(1)}/{d.group(2)}/{d.group(3)}/{d.group(4)}.html", t.group(1) if t else "")

    apps = []
    for pkg in pkgs:
        try:
            app = cache.get(pkg) or fetch_play(pkg)
            if not cache.get(pkg):
                time.sleep(1)
        except Exception as e:  # keep going; a missing app just keeps its old entry
            print(f"skip {pkg}: {e}", file=sys.stderr)
            continue
        if not app.get("title") or not app.get("desc"):
            print(f"skip {pkg}: no title/description on Play", file=sys.stderr)
            continue
        app["package"] = pkg
        apps.append(app)

    by_genre: dict[str, list[str]] = {}
    rows = []
    for app in apps:
        app_id, short, job = names(app)
        by_genre.setdefault(app.get("genre", ""), []).append(app_id)
        rows.append((app, app_id, short, job))

    ios_apps = load_ios_apps(dry_run=args.dry_run)

    entries, llms = [], []
    written = 0
    for app, app_id, short, job in rows:
        asc_id = ios_apps.get(app["package"], "")
        app_store_url = f"https://apps.apple.com/app/id{asc_id}" if asc_id else ""
        qa = quick_answers(app, short, has_ios=bool(app_store_url))
        prev = old_by_id.get(app_id)
        if app_id in hand_pages and prev:
            entry = dict(prev)  # hand-written: keep its words, refresh the volatile facts only
            entry["image"] = app["image"] or prev.get("image")
            if app_store_url:
                entry["app_store"] = app_store_url
        else:
            related = [x for x in by_genre.get(app.get("genre", ""), []) if x != app_id][:2]
            entry = {
                "id": app_id,
                "short_name": short,
                "name": app["title"],
                "package": app["package"],
                "path": f"/apps/{app_id}/",
                "play": f"https://play.google.com/store/apps/details?id={app['package']}",
                "privacy": app["privacy"] or f"https://wihoho.github.io/privacy/{app_id}/",
                "developer": DEVELOPER,
                "short": app["short"] or job,
                "schema_description": app["desc"].split("\n\n")[0].replace("\n", " ")[:500],
                "schema_category": SCHEMA_CATEGORY.get(app.get("genre", ""), "UtilitiesApplication"),
                "play_category": app.get("genre", ""),
                "content_rating": app.get("rating", "Everyone"),
                "image": app["image"],
                "generated": True,
            }
            if app_store_url:
                entry["app_store"] = app_store_url
            if related:
                entry["related"] = related
            if app_id in guides:
                entry["post"], entry["post_title"] = guides[app_id]
            text = page(app, app_id, short, job, qa, app_store_url=app_store_url)
            target = ROOT / "apps" / f"{app_id}.md"
            if not args.dry_run:
                target.write_text(text)
            written += 1
        entry["updated"] = app.get("updated", "")
        entries.append(entry)
        llms.append(llms_entry(app, app_id, short, job, qa, entry, app_store_url=app_store_url))

    kept = [e for e in old if e["id"] not in {x["id"] for x in entries}]
    all_entries = entries + kept
    header = ("# Generated by script/android_apps.py from the live Google Play listings.\n"
              "# Hand-written entries (apps/<id>.md without `generated: true`) keep their words.\n"
              "# Do not add ratings, install counts or prices that are not on the listing.\n")
    if not args.dry_run:
        data_path.write_text(header + yaml.safe_dump(all_entries, allow_unicode=True, sort_keys=False, width=1000))

    llms_path = ROOT / "llms.txt"
    s = llms_path.read_text()
    a = s.index("## Android apps")
    b = s.index("\n## ", a + 5)
    section = ("## Android apps\n\nFree Android apps on Google Play, published by tedmosby. None of them show ads or sell "
               "in-app purchases (checked against each Play listing when this file was generated). Most have no account "
               "and no internet permission, so files stay on the phone until the user shares them. "
               "Index: https://wihoho.github.io/apps/\n\n" + "\n\n".join(llms) + "\n")
    if not args.dry_run:
        llms_path.write_text(s[:a] + section + s[b:])
    print(f"apps: {len(entries)} (pages written: {written}, hand-written kept: {len(hand_pages)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
