# V60 Brewers Cup India 2026 — Social design kit

Start with **00-Design-Guide.html** (12 pages): colours, type, tile sizes, the frame, components, logos, photos, templates, agreed wording and how to automate.

## What's here
| Folder / file | What |
|---|---|
| `templates/` | One HTML file per post type, plus `kit.css` (all tokens) and `kit.js` (fills a template from data). Open any template in Chrome to see it with sample data; add `?size=square`, `?size=story` or `?size=og` to the address for other sizes. |
| `render.py` | Turns a jobs file into PNGs with headless Chromium. `pip install playwright && playwright install chromium`, then `python render.py posts.example.json`. |
| `posts.example.json` | One job for every example image. Start your automation from this. |
| `tokens.json` | Every colour, type size, rule and approved wording as data. |
| `assets/v60/` | V60 Brewers Cup emblem, HARIO India, ThreeSixty, pattern band (SVG tile + a ready 1920 px strip), paper grain, city art (Kerala backwaters). |
| `assets/partners/` | Authentic8 (Verified by), Ethik (Authentication sponsor), Kerala Coffee Festival, Rotana Motors, Ekata, Subko. All transparent. |
| `fonts/` | Noto Sans, woff2 (Open Font License). |
| `sample-photos/` | Event photos to test with. Replace with each round's own photos. |
| ` (examples are not shipped with the skill) ` | Every template rendered (JPG previews; render.py writes PNG or JPG, by the file name you give it). |

## Templates
| Template | Post | Main fields |
|---|---|---|
| `v60-announce` | Next round | `title` (city), `cityArt`, `facts[]`, `cta` |
| `v60-judges` | Judge panel (2–6) | `judges[]` with `name`, `title`, optional `photo` (initials if missing) |
| `v60-recap` | Round in numbers | `title`, `photo`, `stats[]` |
| `v60-thanks` | Thank you + partners | `title`, `body`, `partners[]` (label + logo), `cityArt` |
| `v60-winner` | One winner / runner-up | `award` (winner, 1st-runner-up, 2nd-runner-up), `city`, `name`, `sub`, `photo` |
| `v60-podium` | All three results | `title`, `date`, `winner`, `firstRunner`, `secondRunner` |
| `v60-share` | Certificate share card with Ethik band | `role`, `city`, `name`, `photo` — natural size `og` 1200 × 630 |

Sizes: `portrait` 1080 × 1350 (default), `square` 1080 × 1080, `story` 1080 × 1920 (keeps out of the top 220 px and bottom 300 px), `og` 1200 × 630.

## Rules that matter most
1. The frame never moves: pattern band top and bottom, emblem at the top, credits row at the bottom.
2. Award titles, role quotes and the blockchain wording are approved. Take them from `tokens.json`; don't rewrite them. Say "Ethereum Sepolia", never "testnet".
3. Photos stay in colour, inside the maroon frame.
4. Check every rendered PNG before it posts. Long names shrink to fit, but look anyway.
