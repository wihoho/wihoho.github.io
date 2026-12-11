#!/usr/bin/env python3
"""Write how-to guides (blog posts) for Android apps that have none yet, from their LIVE Play listing.

Why (owner 2026-12-11): AI assistants answer "how do I <task> on Android" and "best free <job> app without ads"
from pages they can find. Each app gets one practical guide in the style of the November posts: steps, what it
cannot do, honest limits. Facts come only from the app's Play listing:

  1. a writer model drafts the post from the listing (style example: an existing hand-written guide);
  2. a checker model lists every claim about the app that the listing does not support;
  3. one rewrite without those claims, re-checked; still unsupported -> the guide is skipped (tried again next run).

Runs on the host only: the models are behind the local claude-gateway (127.0.0.1:7861, key in
~/.config/claude-gateway.env). Posts carry `app_id:` so script/android_apps.py links them from the app page.

Usage: python3 script/app_guides.py --max 3            (writes up to 3 new posts, in _data/android_packages.txt order)
       python3 script/app_guides.py --only plaincut     (one app)
       python3 script/app_guides.py --max 1 --dry-run   (print the post, write nothing)
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import android_apps  # noqa: E402  (fetch_play, names)

ROOT = Path(__file__).resolve().parent.parent
GATEWAY = "http://127.0.0.1:7861/v1/chat/completions"
WRITER = "claude-opus-5-5"
CHECKER = "claude-sonnet-5-5"
STYLE_POST = ROOT / "_posts" / "2026-11-08-make-a-quiet-video-louder-on-android.md"
BANNED = re.compile(r"\b(\d[\d,.]*\s*(\+\s*)?(downloads|installs|users|reviews)|rated \d|\d(\.\d)?\s*stars?|★|"
                    r"best app|#1|number one|award)\b", re.I)


def gateway_key() -> str:
    for line in open(Path.home() / ".config/claude-gateway.env", encoding="utf8"):
        if line.startswith("API_KEYS="):
            return line.split("=", 1)[1].strip().strip('"').split(",")[0]
    raise SystemExit("no API_KEYS in ~/.config/claude-gateway.env")


def chat(model: str, prompt: str, timeout: int = 900) -> str:
    body = json.dumps({"model": model, "messages": [{"role": "user", "content": prompt}]}).encode()
    req = urllib.request.Request(GATEWAY, body, {"Authorization": f"Bearer {gateway_key()}",
                                                 "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)["choices"][0]["message"]["content"]


def json_block(text: str) -> dict:
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError("no JSON in model output")
    return json.loads(m.group(0))


WRITE_PROMPT = """You write one practical how-to blog post for wihoho.github.io about an Android app, in the style of
the EXAMPLE POST below: plain, concrete, numbered steps, a section on what the app cannot do, no hype.

THE APP'S GOOGLE PLAY LISTING (the ONLY source of facts about the app; today it is free, with no ads and no in-app
purchases, as Play shows)
Title: {title}
Short description: {short}
Full description:
{desc}

RULES
- Pick the task a real person would search for, e.g. "How to <do the main job> on Android" (or a sharper variant).
  The title must name the task, not the app.
- Every statement about the app must be supported by the listing above. Do not invent features, menu names,
  limits, numbers, prices, ratings, install counts or comparisons with other apps. If unsure, leave it out.
- Say it is free with no ads only once, plainly. No superlatives ("best", "#1").
- Link the app as [{short_name}](/apps/{app_id}/) in the first paragraph.
- 350 to 700 words of Markdown body. Use "## " headings. No H1. No front matter. No Liquid tags.
- Mention one honest limit the listing states (or that follows directly from what it says it does not do).

EXAMPLE POST (style only; its facts are about a different app)
{example}

Answer with JSON only:
{{"slug": "lowercase-words-with-hyphens (the task, max 8 words)", "title": "...", "description": "one sentence, max 160 characters", "body": "markdown"}}
"""

CHECK_PROMPT = """You check a blog post against an Android app's Google Play listing. List every statement in the
POST about the app (features, steps, limits, numbers, privacy, price) that the LISTING does not support. General
how-to advice that is not about the app is fine. "Free, no ads, no in-app purchases" is supported (Play shows it).

LISTING
Title: {title}
Short description: {short}
{desc}

POST
{body}

Answer with JSON only: {{"unsupported": ["exact quote from the post", ...]}}  (empty list when everything is supported)
"""


def has_guide(app_id: str) -> bool:
    for post in (ROOT / "_posts").glob("*.md"):
        text = post.read_text()
        if re.search(rf"^app_id:\s*{re.escape(app_id)}\s*$", text[:600], re.M) or f'id="{app_id}" content="guide' in text:
            return True
    data = (ROOT / "_data/apps.yml").read_text()
    m = re.search(rf"^- id: {re.escape(app_id)}\n(?:  .*\n)*?  post: (\S+)", data, re.M)
    return bool(m)  # hand-written entries name their guide in apps.yml


def write_guide(app: dict, app_id: str, short: str, log=print) -> dict | None:
    example = STYLE_POST.read_text().split("---", 2)[2].strip()
    ctx = dict(title=app["title"], short=app["short"], desc=app["desc"][:4000], short_name=short, app_id=app_id)
    post = json_block(chat(WRITER, WRITE_PROMPT.format(example=example, **ctx)))
    for attempt in range(2):
        body = post.get("body", "")
        problems = []
        if BANNED.search(body):
            problems.append(f"banned claim: {BANNED.search(body).group(0)!r}")
        if "{%" in body or "{{" in body:
            problems.append("Liquid tag in body")
        if f"/apps/{app_id}/" not in body:
            problems.append("no link to the app page")
        if not 250 <= len(body.split()) <= 900:
            problems.append(f"{len(body.split())} words")
        chk = json_block(chat(CHECKER, CHECK_PROMPT.format(body=body, **{k: ctx[k] for k in ("title", "short", "desc")})))
        problems += [f"unsupported: {q}" for q in chk.get("unsupported", [])]
        if not problems:
            return post
        log(f"  {app_id}: round {attempt + 1} problems: " + "; ".join(problems)[:500])
        if attempt == 0:
            post = json_block(chat(WRITER, WRITE_PROMPT.format(example=example, **ctx)
                                   + "\n\nYOUR PREVIOUS DRAFT HAD THESE PROBLEMS; write it again without them:\n- "
                                   + "\n- ".join(problems) + f"\n\nPREVIOUS DRAFT\n{body}"))
    return None


def save(post: dict, app: dict, app_id: str) -> Path:
    slug = re.sub(r"[^a-z0-9-]+", "-", post["slug"].lower()).strip("-")[:70] or app_id
    now = dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=5)  # Jekyll skips future-dated posts
    path = ROOT / "_posts" / f"{now:%Y-%m-%d}-{slug}.md"
    n = 2
    while path.exists() or list((ROOT / "_posts").glob(f"*-{path.stem[11:]}.md")):
        path = ROOT / "_posts" / f"{now:%Y-%m-%d}-{slug}-{n}.md"
        n += 1
    fm = ["---", "layout: post", f"title: {json.dumps(post['title'], ensure_ascii=False)}",
          f"description: {json.dumps(post['description'][:180], ensure_ascii=False)}", f"image: {app['image']}",
          f"date: {now:%Y-%m-%d %H:%M:%S} +0000", "author: wihoho", f"app_id: {app_id}", "generated: true", "---", ""]
    body = post["body"].strip()
    path.write_text("\n".join(fm) + "{% raw %}\n" + body + "\n{% endraw %}\n\n"
                    + f'{{% include play-cta.html id="{app_id}" content="guide" %}}\n')
    return path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max", type=int, default=3)
    ap.add_argument("--only")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    pkgs = [l.split("#")[0].strip() for l in (ROOT / "_data/android_packages.txt").read_text().splitlines()]
    done = 0
    for pkg in [p for p in pkgs if p]:
        if done >= args.max:
            break
        app_id = pkg.rsplit(".", 1)[-1].replace("_", "-")
        if (args.only and app_id != args.only) or has_guide(app_id):
            continue
        try:
            app = android_apps.fetch_play(pkg)
            if not app.get("desc") or app.get("contains_ads") or app.get("iap"):
                print(f"skip {app_id}: no listing text, or Play shows ads / in-app purchases")
                continue
            _, short, _ = android_apps.names(app)
            print(f"writing guide for {app_id} ({app['title']})")
            post = write_guide(app, app_id, short)
        except Exception as e:  # noqa: BLE001 - one app must not stop the rest
            print(f"  {app_id}: failed: {str(e)[:300]}")
            continue
        if not post:
            print(f"  {app_id}: skipped (claims not supported by the listing after a rewrite)")
            continue
        if args.dry_run:
            print(json.dumps(post, ensure_ascii=False, indent=1))
        else:
            print(f"  wrote {save(post, app, app_id).name}")
        done += 1
    print(f"guides written: {done}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
