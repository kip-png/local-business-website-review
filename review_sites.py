#!/usr/bin/env python3
"""Review small-business homepages for a few plain, checkable signals.

For each website in the input CSV this script loads the homepage in a real
(headless) browser and records four things an owner can verify in a minute:

  online_booking      a "book / schedule / appointment" link, button or known scheduling widget
  pricing_or_financing  any price, pricing link or financing mention
  mobile_viewport     the tag that lets a page fit a phone screen
  copyright_year      the newest copyright year printed on the page

Every answer is YES, NO or UNKNOWN. UNKNOWN means the page was blocked or the
signal could not be read. It is never treated as a NO.

Scope is the homepage only. Nothing is clicked, no forms are submitted and no
logins are used. A NO means "not seen on the homepage", not "missing from the site".

Usage:
    python3 review_sites.py sites.csv results.csv
"""
import asyncio
import csv
import datetime
import re
import sys

from playwright.async_api import async_playwright

BOOKING_WORDS = re.compile(r"\b(book|schedule|scheduling|appointment)\b", re.I)
BOOKING_WIDGETS = re.compile(
    r"calendly|acuityscheduling|housecallpro|scheduleengine|servicetitan|jobber|chilipiper|booking|scheduler",
    re.I,
)
PRICING_LINKS = re.compile(r"pric(?:e|ing)|financ|payment.plan", re.I)
MONEY = re.compile(r"\$\s?\d[\d,.]*")
COPYRIGHT = re.compile(r"(?:copyright|\u00a9|\(c\))\s*(?:\d{4}\s*[-/]\s*)?(20\d{2})", re.I)
BLOCKED = re.compile(r"verify you are human|access denied|just a moment|checking your browser", re.I)

READ_PAGE = """() => ({
  url: location.href,
  title: document.title,
  text: document.body ? document.body.innerText : '',
  viewport: Array.from(document.querySelectorAll('meta[name="viewport" i]')).map(e => e.content),
  links: Array.from(document.querySelectorAll('a[href]')).map(a => ({text: a.innerText.trim(), url: a.href})),
  buttons: Array.from(document.querySelectorAll('button, [role="button"], input[type="submit"]'))
    .map(b => (b.innerText || b.value || '').trim()),
  widgets: Array.from(document.querySelectorAll('iframe[src], script[src]')).map(e => e.src),
})"""

OUT_FIELDS = [
    "name", "category", "website", "final_url", "http_status", "page_read",
    "online_booking", "pricing_or_financing", "mobile_viewport", "copyright_year",
    "uses_https", "evidence", "checked_at",
]


def judge(row, page, status):
    """Turn what the browser saw into YES / NO / UNKNOWN answers."""
    text = page["text"]
    readable = status == 200 and len(text) > 400 and not BLOCKED.search(page["title"] + " " + text[:300])
    row["final_url"] = page["url"]
    row["http_status"] = status
    row["uses_https"] = "YES" if page["url"].startswith("https://") else "NO"
    if not readable:
        row["page_read"] = "NO"
        row["evidence"] = "Homepage was blocked or too short to read. No conclusions drawn."
        return row

    row["page_read"] = "YES"
    booking = [a["text"] for a in page["links"] if BOOKING_WORDS.search(a["text"])]
    booking += [b for b in page["buttons"] if BOOKING_WORDS.search(b)]
    widgets = [w for w in page["widgets"] if BOOKING_WIDGETS.search(w)]
    row["online_booking"] = "YES" if booking or widgets else "NO"

    price_links = [a["text"] or a["url"] for a in page["links"] if PRICING_LINKS.search(a["text"] + " " + a["url"])]
    money = MONEY.findall(text)
    financing_text = re.search(r"financ|payment plan", text, re.I)
    row["pricing_or_financing"] = "YES" if price_links or money or financing_text else "NO"

    row["mobile_viewport"] = "YES" if page["viewport"] else "NO"
    years = sorted({int(y) for y in COPYRIGHT.findall(text)})
    row["copyright_year"] = str(years[-1]) if years else "UNKNOWN"

    notes = []
    if booking:
        notes.append("booking: " + "; ".join(dict.fromkeys(booking))[:120])
    if widgets:
        notes.append("scheduler widget found")
    if price_links or money:
        notes.append("pricing: " + "; ".join(dict.fromkeys(price_links + money))[:120])
    row["evidence"] = " | ".join(notes) or "No booking or pricing signals seen on the homepage."
    return row


async def review(browser, limit, site):
    row = {k: "UNKNOWN" for k in OUT_FIELDS}
    row.update(name=site["name"], category=site.get("category", ""), website=site["website"])
    row["checked_at"] = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    url = site["website"] if site["website"].startswith("http") else "https://" + site["website"]
    async with limit:
        page = await browser.new_page(viewport={"width": 1280, "height": 900})
        try:
            response = await page.goto(url, wait_until="domcontentloaded", timeout=40000)
            await page.wait_for_timeout(2500)  # give late-loading widgets a moment
            seen = await page.evaluate(READ_PAGE)
            judge(row, seen, response.status if response else None)
        except Exception as err:  # a site that will not load is a finding, not a crash
            row["page_read"] = "NO"
            row["evidence"] = "Could not load: " + str(err).splitlines()[0][:160]
        finally:
            await page.close()
    print(f"  {row['name']}: read={row['page_read']}", flush=True)
    return row


async def main(src, dst):
    with open(src, newline="", encoding="utf-8-sig") as f:
        sites = [r for r in csv.DictReader(f) if r.get("website")]
    print(f"Reviewing {len(sites)} homepages...")
    async with async_playwright() as pw:
        try:
            browser = await pw.chromium.launch(headless=True)
        except Exception:
            # Playwright's own browser is not installed; use Google Chrome if present.
            browser = await pw.chromium.launch(headless=True, channel="chrome")
        limit = asyncio.Semaphore(4)
        rows = await asyncio.gather(*(review(browser, limit, s) for s in sites))
        await browser.close()
    with open(dst, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=OUT_FIELDS)
        w.writeheader()
        w.writerows(rows)

    read = [r for r in rows if r["page_read"] == "YES"]
    print(f"\nRead {len(read)} of {len(rows)} homepages.")
    for field, label in [("online_booking", "No online booking seen"),
                         ("pricing_or_financing", "No pricing or financing seen"),
                         ("mobile_viewport", "No mobile viewport tag")]:
        print(f"  {label}: {sum(r[field] == 'NO' for r in read)} of {len(read)}")
    print(f"Results written to {dst}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    asyncio.run(main(sys.argv[1], sys.argv[2]))
