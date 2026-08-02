# GeetAI Studio — Content Pool

This directory holds all content to be distributed by `publisher.py`. The
publisher picks up `.json` and `.md` files, publishes them to configured
platforms, and skips any content it has already published (tracked via
`publish_state.json`).

## Directory Layout

```
content_pool/
  README.md           ← this file
  ready/              ← files here get published
  published/          ← publisher moves files here after success (optional)
  templates/          ← content templates
  scheduled/          ← time-gated content (YYMMDD_ prefix)
```

## Content Formats

### JSON Format (preferred)

```json
{
  "title": "Best Budget TWS Earbuds Under 1000 – July 2026",
  "content": "<p>Full HTML or markdown content here...</p>",
  "format": "html",
  "status": "publish",
  "tags": ["tws", "earbuds", "budget", "amazon deals"],
  "categories": ["Electronics", "Audio"],
  "canonical_url": "https://geetaistudio.in/deals/best-budget-tws-july-2026",
  "platforms": ["wordpress", "medium", "devto"],
  "seo": {
    "meta_description": "Top 5 budget TWS earbuds on Amazon India. Prices start at 799.",
    "focus_keyword": "budget tws earbuds india"
  }
}
```

### Markdown Format

```markdown
---
title: Best Kitchen Appliances Under 2000 – July 2026
status: publish
tags: [kitchen, appliances, mixer-grinder, home]
---
# Best Kitchen Appliances Under 2000

Your markdown content goes here...

## Top Pick: Lifelong Mixer Grinder

[Check price on Amazon](https://www.amazon.in/dp/B09G9B33JG?tag=geetai-21)
```

## Content Template

Copy this into `ready/` with a descriptive filename:

```json
{
  "title": "TOP_PRODUCT_TITLE",
  "content": "<h2>Why We Love TOP_PRODUCT_NAME</h2><p>PRODUCT_DESCRIPTION — typically 3-4 sentences highlighting key features, value proposition, and who it's best for.</p><h3>Key Features</h3><ul><li>FEATURE_1</li><li>FEATURE_2</li><li>FEATURE_3</li></ul><h3>Price & Availability</h3><p><strong>Current Price:</strong> ₹PRICE <s>₹ORIGINAL_PRICE</s> (DISCOUNT% off)</p><p><strong>Rating:</strong> RATING/5 on Amazon.in</p><a href=\"AFFILIATE_LINK\" rel=\"nofollow sponsored\">View on Amazon</a><hr/><p><em>GeetAI Studio may earn a commission on qualifying purchases.</em></p>",
  "format": "html",
  "status": "draft",
  "tags": ["deals", "amazon-india", "CATEGORY"],
  "categories": ["Deals"],
  "canonical_url": "",
  "seo": {
    "meta_description": "",
    "focus_keyword": ""
  }
}
```

## Platform-Specific Notes

| Platform    | Max Title  | Max Body     | Tags Allowed | Rate Limit   |
|-------------|------------|--------------|--------------|--------------|
| WordPress   | none       | none         | unlimited    | 10/hr        |
| Medium      | none       | none         | 5            | 5/hr         |
| Dev.to      | 128 chars  | none         | 4            | 10/hr        |

## Automation Workflow

1. Content writer drops `.json` files into `ready/`
2. `daily_pipeline.sh` calls `publisher.py` at scheduled intervals
3. Published items tracked in `/opt/repos/geetaistudio/data/publish_state.json`
4. After successful publish, move files to `published/` or delete

## Disclosures

All published content must include an affiliate disclosure per Amazon Associates
Operating Agreement. The publisher appends this automatically if not detected:

> *GeetAI Studio is a participant in the Amazon Associates Program. As an Amazon
> Associate we earn from qualifying purchases. Product prices and availability
> are accurate as of the date/time indicated and are subject to change.*
