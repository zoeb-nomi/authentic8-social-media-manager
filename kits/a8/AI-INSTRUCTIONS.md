# Authentic8: instructions for an AI making social posts

Read this file first. Then read `DESIGN-SYSTEM.md` for the full specification, `tokens.json` for the values as data, and search `assets/manifest.json` for pictures. Everything you need for an on-brand post is in this folder. **Use only what is in this folder. Do not invent logos, colours, fonts, illustrations, numbers, clients, quotes or events.**

## 1. Who Authentic8 is (so the post sounds right)
Authentic8 makes products and moments provably real. A product, certificate, artwork or machine gets a unique, encrypted NFC chip or QR code. Anyone taps or scans it with a phone and sees its verified record and history, kept secure on the blockchain. Line: **"Authenticate Digitally from Production to Purchase"**. Short form: **"Authenticate Digitally"**. Website: **authentic8.tech**.

Today the work you will post about most is **certificates for events**: the V60 Brewers Cup India 2026 and the Karnataka State Judo Championships. It also covers brands and supply chains (PwC seafood, Stroke equipment, SS Art Gallery fine art).

The tone is plain, sure and factual. Use short sentences. Do not use hype, exclamation marks or emoji. Use British/Indian spelling (colour, organiser). Approved words are in `tokens.json → words` and `DESIGN-SYSTEM.md §12`.

## 2. Pick a route
**Route A: templates (the fastest and safest route).** Fill a template with data and render it to a JPG or PNG.
1. Choose the template from the table in §4.
2. Write a job (JSON) with `template`, `size`, `theme`, `out` and `data`. You can copy any job from `posts.example.json` (46 jobs, one per example image).
3. Run `python render.py my-posts.json`. It needs `pip install playwright && playwright install chromium`.
4. Open every output file and work through the checklist in §8.

**Route B: compose from scratch.** Use this when no template fits, or when you work in Figma, Canva, SVG or your own HTML.
- Follow `DESIGN-SYSTEM.md` exactly: the canvas sizes, the frame, the type scale and the colours.
- Start from `templates/kit.css`, which holds all the tokens as CSS variables.
- Copy the frame markup from any template: `<header class="top">`, `<main class="body">` and `<footer class="foot">`.
- In tools that cannot read SVG, use the PNG wordmarks in `assets/brand/`.

Never edit a rendered image by hand. Change the data or the template, then render again.

## 3. Decide before you design
Answer each of these in one line. If you cannot, ask the person.
- **Goal:** what should one reader do or feel? For example: trust a certificate, see that an event happened, sponsor the next one, book a demo, or read a case study.
- **Where:** the platform decides the size.

  | Platform | Size |
  |---|---|
  | Instagram feed | `portrait` 1080×1350 |
  | LinkedIn, Facebook, X | `square` 1080×1080 |
  | Story, Reel cover, WhatsApp status | `story` 1080×1920 |
  | Link preview | `og` 1200×630, with `a8-record` only |

- **One message:** one headline of 9 words or fewer, one picture and one action.
- **Proof:** where does each fact come from? If it is not on authentic8.tech, in `tokens.json → words.facts`, or given by the person, do not state it.

## 4. Choose the template
| Message | Template | Fields to fill |
|---|---|---|
| One big statement or announcement | `a8-statement` | `title` + `titleKey`, `lede`, `art` (an illustration, or leave it out), `cta` |
| How it works (always three steps) | `a8-process` | `title` + `titleKey`, `steps[]` with `art`, `title`, `line` |
| A case study | `a8-case` | `photo`, `chip` ("Verified" or empty), `category`, `title` + `titleKey`, `facts[]` (2–3 `label`/`value`), `link` |
| A verified object, as the app shows it | `a8-record` | `photo`, `state`, `object`, `title`, `subtitle`, `fields[]` (2–4), `tagLine`. Also available at `og` size for link previews. |
| A client quote | `a8-quote` | `quote`, `name`, `role`, `logo`, `logoDark` |
| An event with Authentic8 certificates (before or after) | `a8-event` | `photo`, `date` (YYYY-MM-DD), `title` + `titleKey`, `venue`, `partners[]` (2–4 `label`/`logo`) |
| Why a brand should sponsor authentication | `a8-sponsor` | `title` + `titleKey`, `points[]` (3–5 `title`/`line`), `cta` |
| One real photo with what it shows | `a8-moment` | `photo`, `position` (e.g. `"50% 40%"`), `kicker`, `title` + `titleKey`, `caption` |
| Real app screens from a project | `a8-screens` | `art` (shown whole, never cropped), `bleed` (true for screens on a black or white backing), `category`, `title` + `titleKey`, `lede`, `link` |

Every template also takes:
- `topic`: the label at the top right, after a red square. Keep it to 1–3 words.
- `footer`: a short line at the bottom right.
- `theme`: `light` or `dark`.

`titleKey` colours **one** word or short phrase of the headline red. It must appear exactly as written in `title`.

There is no "big number" template, on purpose. The website states no confirmed statistics. Do not make one until the person gives you a confirmed figure.

## 5. Choose the pictures (this is where posts go wrong)
Search `assets/manifest.json`. Every file has a `path`, `kind`, `description`, `notes`, `size` and `usedOn`. Pick by purpose:

| You need | Look in | Rules |
|---|---|---|
| A specific project or event | `assets/projects/<client>/` (v60-brewers-cup, karnataka-judo, ss-art-gallery, pwc, stroke) | Use only that client's files for that client's post. Read each file's `notes`. |
| How it works, an explainer | `assets/illustrations/process-*.svg` | The three steps, in this order: tag, scan, verified. Do not draw new ones. |
| The certificate or object itself | `v60-brewers-cup/printed-certificate.jpg`, `live-certificate-screen.jpg`, `certificate-share-preview.png` | These are the most "Authentic8" pictures there are. Prefer them. |
| App screens | `projects/*/…-screens.*`, `stroke/app-welcome-phones.png`, `imagery/product/` | Show them whole with `a8-screens`. Never put them in a new phone mock-up. |
| A service or industry topic | `assets/imagery/services/`, `assets/imagery/industries/` | Illustrative artwork from the website's page headers. It sets a mood only: never call it a customer, a product or a photo. Never use it for an event post. |
| A client or partner mention | `assets/partners/` | Use only with a real relationship (see `tokens.json → words.clients`). On dark posts, use `pwc-white.png`, or put the logo on a white tile (`a8-event` does this automatically). |
| A named person | `assets/people/` | Only with their own words or name and role, and only once the person has approved it. |
| Decoration | `assets/backgrounds/` | At most one faint mesh, behind empty space. Never over a photo or behind text. |
| Icons | `assets/icons/`, `assets/brand/check-red.svg` | The check means "Verified": use it only beside something verified. |
| The logo | `assets/brand/` | Red wordmark on light, white wordmark on dark. Never recolour, stretch, outline or place it on a photo. **The favicons are the old blue brand: never use them.** |

If no file fits, say so and ask for a picture. Do not draw a new illustration, generate an image, use a stock photo, or use a logo from memory.

## 6. Composition rules (non-negotiable)
1. **The frame never moves.**
   - Top: the wordmark at the top left, the label at the top right, and a hairline underneath.
   - Bottom: a hairline above, `authentic8.tech` (or a link) at the bottom left, and one short line at the bottom right.
   - Margins are 72 px (48 px on `og`).
   - Stories keep the whole frame out of the top 220 px and the bottom 300 px.
2. **Left-aligned on one margin.** Nothing is centred except the art inside `a8-screens`.
3. **One focal point.** Either the picture or the headline leads. Never put two pictures of equal weight side by side.
4. **Type.**
   - Satoshi only, in weight 500 (headlines, names, buttons) and 400 (text). Never bold 700, italics, or capitals for headlines.
   - Headlines are 54–112 px with tight tracking (−0.04em).
   - Text is at least 22 px on a 1080 px canvas.
   - The wordmark is the only thing in capitals.
5. **Colour.**
   - The background is white or ink `#101010`. Text is ink or white, with secondary text at 60%.
   - Red `#FF0000` covers 5% of the post or less: one key word, the label square, numbers and the check.
   - Never use a red background. The only exception is the sponsor button.
   - Gray `#E4E4E7` backs photos and fields.
6. **Contrast.**
   - Ink on white is 19:1, white on ink is 19:1, and secondary text on white is 5:1.
   - Red on white is 4:1, so use red text only at 24 px or larger. Never put red text on gray (3.2:1).
7. **Square corners everywhere.** No shadows, gradients, glows, outlines on photos, or rounded photos.
8. **Photos** sit full-bleed inside the margins, with the white corner brackets from `.photo`. Never add filters, borders or stickers.
9. **Space.** Keep at least 32 px between blocks. If a post feels full, remove something: shorten the headline, drop a fact, or use a smaller picture.
10. **Dark theme:**
    - The background is ink `#101010`, text is white, and hairlines are white at 16%.
    - The wordmark is white and the button is white with ink text.
    - Logos that are made for light backgrounds go on white tiles.

## 7. Copy rules
- Keep the headline to 9 words or fewer and the lede to 18 words or fewer. Use at most 3 facts and one call to action.
- Use the website's own words. The three steps are always "Tag your product", "Scan NFC or QR", "See it verified". The actions are "Book a Demo", "Read the case study", "Become an Authentication Sponsor" and "Bring Authentic8 to your event". Do not invent slogans.
- **Numbers: none are confirmed.** Do not write counts, percentages, "x times", "thousands of" or any growth claim. Never "unhackable", "100% secure" or "counterfeit-proof". Dates, venues, years and event names from `tokens.json → words.facts` are fine.
- Name things exactly:
  - V60 Brewers Cup India 2026, Mumbai Regional Round, Calicut Regional Round
  - 41st Karnataka State Sub Junior & Mini Judo Championships 2023-24
  - HARIO India, ThreeSixty, Ethik, Karnataka Judo Association
  - PwC, Stroke, SS Art Gallery, WOV Labs
- Write our name in text as "Authentic8": capital A, the numeral 8, one word. AUTHENTIC8 in capitals appears only in the logo.
- Quote people word for word from `tokens.json → words.quotes` or the website. You may shorten a quote with "…", but never change its words.
- Do not claim results (sales, fewer counterfeits, savings) unless the person gives them to you.
- Write a caption and alt text with every post. The alt text describes the picture in one sentence.

## 8. Before you hand over: checklist
- [ ] Right size and theme for the platform.
- [ ] Frame intact; nothing inside the story safe zones.
- [ ] One headline, one picture, one action.
- [ ] Every fact, date, quote and logo traceable to the website, `tokens.json`, or the person. No numbers.
- [ ] Only files from `assets/`. Only the Satoshi font, at 400 and 500.
- [ ] Red on one word at most, plus the label square and check. No red areas.
- [ ] Square corners. No shadows, gradients or rounded photos.
- [ ] Text at least 22 px; headline not cut off. Open the rendered file and look.
- [ ] Illustrative artwork is not presented as a real product, client or event.
- [ ] People shown are the people named, and the person has approved them.
- [ ] File name is `YYYY-MM-DD_platform_topic_size.jpg` (for example `2026-12-10_instagram_v60-calicut_portrait.jpg`). JPG under 1 MB.

## 9. Working with the template system
```json
[{
  "template": "a8-event",
  "size": "portrait",
  "theme": "light",
  "out": "out/2026-11-08_instagram_v60-calicut_portrait.jpg",
  "data": {
    "topic": "Certificates by Authentic8",
    "photo": "assets/projects/v60-brewers-cup/judge-pour-over.jpg",
    "date": "2026-11-07",
    "title": "V60 Brewers Cup India 2026, Calicut Regional Round",
    "titleKey": "Calicut",
    "venue": "Aspin Courtyards, Beach Road, Calicut",
    "partners": [
      {"label": "Sponsor", "logo": "assets/partners/hario-india.png"},
      {"label": "Organiser", "logo": "assets/partners/threesixty.png"},
      {"label": "Authentication sponsor", "logo": "assets/partners/ethik.png"}
    ],
    "footer": "Authenticate Digitally"
  }
}]
```
- **Paths.** Image paths are relative to this folder. `render.py` waits for the fonts and images to load before it takes the picture.
- **Options.**
  - `--scale 2` makes double-size files.
  - `--only text` renders only the jobs whose `out` contains that text.
  - An `out` ending in `.png` gives a PNG; `.jpg` gives a smaller file.
- **Without Python.** Open `templates/a8-event.html?size=square&theme=dark` in Chrome to preview. Add `&data={…url-encoded JSON…}` to fill it with your own data.
- **Long titles** shrink to fit (`data-lines`), but always look at the result.
- **To add a template:**
  1. Copy the closest one in `templates/` and keep the three frame elements.
  2. Link `kit.css` and `kit.js`, and call `KIT.render(defaults, optionalBuildFn)`.
  3. Add a job to `posts.example.json` and describe the template in `README.md` and in §4 above.
- **To change a token** (a colour, size or margin): edit `templates/kit.css` and `tokens.json` together. Then re-render `posts.example.json` to check nothing broke.

## 10. When you are unsure
Ask. Good questions:
- "Is this date or venue confirmed?"
- "Who has approved using this person's photo?"
- "Which page should the link go to?"
- "Has this event happened yet, or is it upcoming?"
- "Can we name this sponsor?"

A short question costs less than a wrong post.
