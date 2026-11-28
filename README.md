# Local business website review

A plain check of 40 local service business websites in Huntsville and Madison County, Alabama. I ran it in October 2026 to answer one question: when a homeowner lands on a local contractor's homepage, can they book a visit or see what the work might cost?

This is my own sample. No business asked for it, nobody was contacted, and it is not client work.

## What I found

I reviewed the homepage of 40 businesses across five trades.

| Trade | Sites | No online booking seen | No pricing or financing seen |
| --- | ---: | ---: | ---: |
| HVAC and plumbing | 15 | 2 | 5 |
| Roofing | 10 | 8 | 3 |
| Pool service | 8 | 6 | 4 |
| Paving and concrete | 5 | 5 | 4 |
| Fencing | 2 | 1 | 1 |
| **Total** | **40** | **22** | **17** |

Two things stood out:

- **Booking splits by trade.** 13 of 15 HVAC and plumbing sites let you book or schedule from the homepage. Only 2 of 10 roofers did, and none of the 5 paving and concrete companies.
- **The basics are already covered.** All 40 sites loaded over HTTPS and all 40 had the tag that makes a page fit a phone screen. Only one showed a copyright year of 2024 or older, and 17 printed no year at all.

Most of these owners already have a working website. Where they could use a hand is the step after someone decides to call: booking, quoting and follow-up. Those are jobs AI tools can help a small office with.

## Why the business names are not here

The full working file has every business, the page each finding came from, and the time it was checked. I left it out of this public copy on purpose. A missing booking button is not a defect, and I do not want a public list that reads like a scorecard on my neighbors' businesses. The numbers above are the real totals from that file.

## How it works

`review_sites.py` loads each homepage in a real browser, the same way a customer would see it, and records four things:

| Check | Counts as YES when |
| --- | --- |
| Online booking | A link, button or known scheduling widget says book, schedule or appointment |
| Pricing or financing | Any price, pricing link or financing mention appears |
| Mobile viewport | The page has the tag that fits it to a phone screen |
| Copyright year | Reports the newest year printed on the page |

Every answer is YES, NO or UNKNOWN. The rules I held it to:

- **UNKNOWN is never a NO.** If a site blocks the check or the page is too short to read, the script says so and draws no conclusion.
- **Homepage only.** A NO means "not seen on the homepage", not "missing from the site". A quote form may already suit a contractor's sales process.
- **Nothing is touched.** No clicks, no form submissions, no logins.
- **Every finding keeps its evidence.** The output records the text that triggered each YES so a person can check it.

In the original run I started with 44 candidates. Three stayed blocked after a real browser visit and one had an unclear business identity, so I dropped all four instead of guessing.

## Run it yourself

```sh
pip install -r requirements.txt
playwright install chromium        # or have Google Chrome installed
python3 review_sites.py sites.example.csv results.csv
```

`sites.example.csv` holds a few well-known placeholder sites so you can see it run. Swap in your own list with the same three columns: `name`, `category`, `website`.

## How I built it

I use AI agents for this kind of work. I set the question, the rules above and the trades to cover. The agents did the searching, wrote the first version of the checks and collected the pages. I reviewed the output, had the blocked and uncertain rows removed, and rewrote the script into the single readable file here.

## Limits

- This is a dated snapshot from October 21, 2026. Websites change.
- The checks look for words and known widgets. A site can offer booking in a way the script does not recognize.
- 40 sites in one county is a sample, not a market study.
