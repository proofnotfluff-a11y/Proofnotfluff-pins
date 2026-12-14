# Decisions, Dec 13, 2026

## proofnotfluff.com retired (full takedown)
- [stated] Todd, live chat, Dec 13, 2026, 6:22 pm CT: "we should retire the proofnotfluff.com website".
- [stated] Todd, live chat, Dec 13, 2026, 6:33 pm CT, picking from four options (holding page, redirect to Etsy shop, full takedown, not yet): "full take down since no one really went there anyway".
- Why it was cheap to drop: Cloudflare Web Analytics, week Nov 30 to Dec 6: 16 visits, 0 from search, 0 calculator uses, 0 upgrades (seo/traffic/weekly.json).
- Kept as is: the domain, every DNS record, hello@proofnotfluff.com (Cloudflare Email Routing), Kit's sending domain (DKIM cka, cka2, DMARC), sales@getproofnotfluff.com. docs/ stays in the repo untouched, so the gates in tools/check_repo.py still pass and the site can come back.
- Done Dec 13 by the task session: 16 GitHub Actions workflows that only fed or checked the site were disabled (not deleted; enable again from the Actions tab): dp_snow, dp_dumpsters, dp_contracts, dp_repairs, dp_flooding, dp_permit_wait, dp-crew-cost, dp_materials, dp_cdot_fees, chicago-geo, inspections-daily, hub-featured, indexnow, rodents-chicago, traffic-weekly, product-health.
- Left running on purpose (they feed lead data, not only pages; with Pages off their docs/ writes publish nothing): permits-chicago, permits-austin, inspections-chicago, licenses-chicago, downstream-leads, exclusive-areas, prospect-enrichment, sender-dns, pm-tracker.
- Todd's step (the agent proxy refuses the GitHub Pages settings API): Settings, Pages, the menu next to "Your site is live at", Unpublish site. Gumroad products that point at members' pages on the site are his to unpublish.
- Etsy: tools/etsy_oauth.py uses the github.io etsy-callback.html only for a first link. The API lister is paused and the Etsy builders stopped Oct 17, so nothing running breaks; a new Etsy link would need a new callback page.
- No run may publish to proofnotfluff.com again without Todd's word in a live chat.
