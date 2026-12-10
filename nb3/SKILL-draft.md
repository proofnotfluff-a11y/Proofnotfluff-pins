---
name: nano-banana-3
description: Make and edit Wobblebop website and social pictures with Google's Nano Banana 3 (gemini-nano-banana-3): new pictures, move or resize a piece, recolor, masked fills, layer splits, layered SVG and upscale. Never for anything inside a game. Draft from the Dec 10, 2026 tests (runs 2 and 3); only what they proved.
---

# Nano Banana 3 for Wobblebop pictures

DRAFT, not installed. Installing needs skill-security-check and Todd's yes.

## Hard rules
1. Wobblebop site and social pictures only. Never inside any game, never game assets (Todd, Dec 10, 2026). Game art stays on Recraft (kids-game scripts/art/make.mjs).
2. Never print, log, commit or paste the key. It is the repo secret GEMINI_PAID_API_KEY in proofnotfluff-a11y/proofnotfluff-pins, used only as a GitHub Actions env var and sent only in the x-goog-api-key header. Scrub it from every saved text. Never ask Todd to paste a key in chat.
3. The free key (kept for video watching) gets HTTP 429 "limit: 0" for this model. Do not use it here.
4. Every run needs a dollar cap from Todd in chat. Code keeps a ledger and refuses any call whose worst case would pass the cap, before sending. On 401, 403 or 429, stop the run.
5. Design prompts get the ambition pass (delusional prompt method); his decided taste (Paper Land look, Oot on model) stays fixed.

## How to run
Use the runner already in the repo: tools/nb3_test.py reads a plan (nb3/plan.json style), sends each step once, saves pictures and a slim record per step, and adds each cost to a ledger. The workflow .github/workflows/nb3-test.yml runs it with the secret and commits the outputs back to the branch. This session's network cannot call the Actions API, so trigger it by pushing the plan to the branch.

## The call
POST https://generativelanguage.googleapis.com/v1beta/interactions
Headers: Content-Type: application/json, x-goog-api-key: <secret>. For svg_layering and upscale also send Api-Revision: 2026-05-20.

Body: {"model": "gemini-nano-banana-3", "input": ..., "response_format": {...}, "generation_config": {...}}
- input: a plain prompt string, or a list of parts: {"type":"image","mime_type":"image/png","data":"<base64>"} and {"type":"text","text":"<prompt>"}.
- response_format: {"type":"image","mime_type":"image/png","aspect_ratio":"16:9"|"1:1"|"9:16","image_size":"1K"|"2K"}; add "background":"transparent" for a see-through PNG.
- generation_config: {"thinking_level":"high"} for new pictures and layer splits.
- Pictures come back as base64 in output_image, outputs[] or the content of model output steps. Skip input steps so a reference is never saved as made.

## Proven recipes (Dec 10, 2026, all HTTP 200)
| Job | What to send | Cost | Result |
|---|---|---|---|
| New picture in a set style | Paper Land screen + Oot crop as image parts, then the prompt; 2K, thinking high | $0.10 at 2K, $0.07 to $0.10 at 1K | Hero and sticker on model, real paper texture; the story drifted (see below) |
| Words in the picture | Say "reads exactly ... Spell both exactly, nothing else written" | $0.10 | "Wobblebop" and "Oot's Story" spelled right |
| Sticker | background transparent | $0.07 | True alpha |
| Move a piece | previous_interaction_id of the picture, prompt: move X, fill where it was, keep everything else exactly | $0.11 at 2K | Moved cleanly, 11% of pixels changed |
| Small fix on a picture | previous_interaction_id, prompt names the one change and keeps the rest exactly | $0.10 at 2K | Kite string joined to Oot's paw, rest unchanged |
| Remake off-model character | new picture with the Oot reference plus a STRICT list of the off-model parts to avoid | $0.12 at 1K | Oot back on model (eyes, tail, face), but pasted-on look and white border; check the scene light |
| Recolor | previous_interaction_id, prompt: change only X to <hex>, keep the rest and transparency | $0.06 | Close hue, not exact hex (asked #2BB3A3, got about #46A598) |
| Masked fill | base image part with annotations [{"type":"image_metadata","reference_type":"base_image"}], then a mask PNG part with reference_type "mask" (lossless, exact size of the base, white = edit, black = keep), then the prompt | $0.08 at 2K | Outside the box 0.004% changed, all within about 20 px of the edge |
| Layer split | the picture as an image part; prompt names each full-canvas layer, asks hidden areas filled in, layers after the first on transparent | $0.17 for 4 layers | Layers restack to the original; output 1344x756 (1K) |
| Layered SVG | Api-Revision header, "response_modalities":["text","image"], generation_config {"thinking_level":"high","image_config":{"aspect_ratio":"1:1","image_size":"1K","task":"svg_layering"}} | $0.10, 86 s | SVG with named groups, editable text, plus a PNG preview |
| Upscale | Api-Revision header, one image part, generation_config {"image_config":{"task":"upscale"}}, image_size 2K | $0.05 | Adds real paper detail, not a blur |

Pricing used (third-party pages, Dec 10, 2026): $0.0336 a picture at 1K, $0.0504 at 2K, $7.50 per million thinking tokens. A follow-up edit also bills the earlier picture as input. Google's bill is the final word.

## Before using an output
- Fix exact brand hex values in a design tool after a recolor.
- Upscale a layer if it must be bigger than 1K.
- The SVG loads its font from Google Fonts; self-host the font before it goes on wobblebop.com.
- Leave a margin around a masked box.
- New scenes can drift Oot off model (the 9:16 story grew a long tail). Always send the Oot reference and check him against it.
- Resizing by edit does not work: asked 30% bigger twice, got about 15% then about 3%. Ask for the size in a new picture.
- Fresh reviewer scores on first pass were 3.8 to 4.5; plan one fix edit per picture before publishing.
- A fresh look at every picture before it goes on the site or a post; Todd approves posts (Publer "Every post").
