# Authentic8: design system

This is the full specification behind the social kit. The same values are in `tokens.json` (as data) and `templates/kit.css` (as CSS variables). Everything is taken from the Authentic8 website (authentic8.tech, measured on the current build). Where the website and social posts differ, §13 says how.

## 1. The brand in one paragraph
Authentic8 proves that things are real. The brand looks like a certificate or a record: white paper, black ink, one stamp of red, thin rules and square corners. Real objects and real people carry it: certificates being handed over, judges at work, a painting, a machine, a catch of tuna. It never decorates. It shows the thing and says that it is verified. Line: **"Authenticate Digitally from Production to Purchase"**.

## 2. Colour
### 2.1 Palette
| Token | Value | Role |
|---|---|---|
| red | `#FF0000` | The wordmark, one key word, the label square, step numbers, the check, the sponsor button |
| ink | `#101010` | Text, buttons, the dark-theme background |
| paper | `#FFFFFF` | The light-theme background |
| gray | `#E4E4E7` | Behind photos, panels, field backing |
| mist | `#F4F4F5` | Soft fields (the website uses gray at 38%) |
| soft | `rgba(16,16,16,.6)` = `#707070` on white | Secondary text on light |
| line | `rgba(16,16,16,.12)` | Hairlines on light (the website uses `.09`) |
| dark.soft | `rgba(255,255,255,.62)` | Secondary text on dark |
| dark.line | `rgba(255,255,255,.16)` | Hairlines on dark |
| dark.field | `#1B1B1B` | Fields on dark (the website's row hover) |

**Website-only colours:**
- `#C80000` for error text and small red text on a red wash.
- The red wash itself, `rgba(255,0,0,.06)`, behind badges.
- `#000` black.

Do not use these as brand colours in posts. Colours inside client pictures (PwC orange, Stroke yellow, the blue seafood banner) belong to those pictures only. **The old blue favicon colour is not a brand colour.**

### 2.2 Proportions
- Paper (or ink on dark posts): about 75%.
- Ink and hairlines (or white): about 20%.
- Red: 5% or less.

Red is a stamp, not a fill.

### 2.3 Contrast (WCAG)
| Text on background | Ratio | Use |
|---|---|---|
| ink on white | 19.0 | everything |
| ink on gray / mist | 15.0 / 17.3 | everything |
| soft on white | 5.0 | secondary text, 22 px or larger |
| white on ink | 19.0 | dark theme |
| dark.soft on ink | 7.6 | secondary text on dark |
| red on white | 4.0 | large text only (24 px or larger) |
| red on ink | 4.8 | large text, numbers |
| white on red | 4.0 | the sponsor button only (28 px, weight 500) |
| red on gray | 3.2 | never as text |

## 3. Typography
### 3.1 Family
**Satoshi** (Indian Type Foundry), weights **400** and **500** only.
- The files are `fonts/Satoshi-400.otf` and `fonts/Satoshi-500.otf`.
- Satoshi is free for commercial use under the Fontshare licence.
- The fallback is `system-ui, sans-serif`, used only if the font cannot load. Never substitute another named font.

### 3.2 Website type scale (measured at 1440 px wide)
| Style | Size / line | Tracking | Notes |
|---|---|---|---|
| Hero H1 | 76 / 79, weight 500 | −0.04em | "Authenticate Digitally from Production to Purchase" (`clamp(40px, 5.3vw, 84px)`) |
| Process step H3 | 72 / 76, weight 500 | −0.045em | white on ink: "Tag your product" |
| Case-study H1 | 59 / 62, weight 500 | −0.045em | |
| Section H2 | 53 / 56, weight 500 | −0.032em | |
| Case-study H2 / H3 | 39 / 42 and 35 / 38, weight 500 | −0.032em | |
| Mobile menu link | 32 / 51, weight 500 | −0.03em | |
| Lead | 22 / 34, weight 400 | 0 | soft colour |
| Body | 17 / 27, weight 400 | 0 | |
| Caption on photo | 15 / 24, weight 400 | 0 | white |
| Nav, section label | 14 / 22, weight 400 | 0 | label in soft |
| Button | 14, weight 500, 40 px high, 18 px side padding | −0.005em | ink fill, white text, 0 radius |
| Small, badge | 13, weight 400–500 | 0 | |

### 3.3 Social type scale (on a 1080 px canvas)
| Style | Size | Line | Tracking | Weight |
|---|---|---|---|---|
| Display (statement) | 112 | 0.98 | −0.045em | 500 |
| Title | 60–80 (54 on square) | 1.02 | −0.04em | 500 |
| Date number (event) | 168 (120 square) | 0.8 | −0.06em | 500, red |
| Quote | 44–58 (red quote mark 160–200) | 1.18 | −0.03em | 500 |
| Lede | 32 | 1.4 | −0.01em | 400, soft |
| Body / caption | 22–26 | 1.4 | 0 | 400, soft |
| Label (top right) | 22–24 | 1.2 | 0 | 500, with a 12 px red square before it |
| Fact label | 20 | 1.2 | 0 | 400, soft |
| Fact value | 26–30 | 1.2 | −0.015em | 500 |
| Button | 28 | 1 | −0.01em | 500 |
| Step number | 22 | 1 | 0 | 500, red, "01" |

Rules:
- Headlines are 3 lines at most. Sentence case only; no all-caps headlines.
- No weights other than 400 and 500. No italics.
- Red on one key word at most. Keep at least 32 px between text blocks.

## 4. Layout
### 4.1 Canvases
| Name | Size | Use | Bars |
|---|---|---|---|
| portrait | 1080 × 1350 | Instagram feed (default) | top 132, bottom 112 |
| square | 1080 × 1080 | LinkedIn, Facebook, X | top 120, bottom 100 |
| story | 1080 × 1920 | Stories, Reel covers, WhatsApp status | top 132, bottom 112; the frame stays out of the top 220 and bottom 300 |
| og | 1200 × 630 | Link preview (`a8-record`) | margin 48 |

Margins are 72 px (48 on og). The content area sits between the top and bottom bars, inside the margins.

### 4.2 The frame (identical on every post)
- **Top bar:** the wordmark (22 px high) on the left and the label on the right, with a 1 px hairline below.
- **Bottom bar:** a 1 px hairline above. `authentic8.tech` (or a link, such as `authentic8.tech/case-studies`) sits on the left in 22 px weight 500, in ink. One short line sits on the right in soft.
- Everything is left-aligned on the margin.

### 4.3 Spacing
- The base unit is 4 px; most gaps are multiples of 8.
- Gaps between blocks: 24, 32, 40 or 48.
- Headline to lede: 12–30. Photo to text: 36–48. Text to the bottom bar: 32–44.
- Fact cells have 24 px padding.

### 4.4 The website grid (for reference)
- Maximum width 1320 px.
- Outer margin `clamp(20px, 4vw, 64px)`.
- Section spacing `clamp(110px, 12vw, 200px)`.
- Corner radius 0 everywhere (except round avatars).

## 5. Components
Each component exists as CSS in `templates/kit.css`.
| Component | Spec | Website origin |
|---|---|---|
| Button | Ink fill, white text, Satoshi 500 28 px, 84 px high, 36 px side padding, `→` after, square. On dark: white fill, ink text. `.btn.red` (red fill, white text) is for "Become an Authentication Sponsor" only. | "Book a Demo" (ink, 40 px, 0 radius) |
| Label | Satoshi 500 22–24 px with a 12 px red square before it | Section names |
| Photo | Full-bleed inside the margins on gray, with four white corner brackets (30 px, 3 px stroke, 18 px in) | The website's corner marks (14 px, 1 px, 18 px in), made bolder for phone screens |
| Verified chip | White box 52 px high, red check (32 px) and "Verified", 22 px weight 500, placed bottom right on a photo | Hero records |
| Facts row | 2–3 columns split by 1 px hairlines; soft label above a weight-500 value | Case-study facts |
| Record card | Object type, title, subtitle, a 2–4 field grid and a tag line, beside the object's photo | The hero's live records |
| Quote | Red quote mark, Satoshi 500 quote, hairline, name (500) and role (soft), client logo | Home testimonials |
| Process step | Isometric drawing, red "01" number, title, one line | The home process section |
| Partner row | Label ("Sponsor", "Organiser", "Authentication sponsor") above a logo, split by hairlines. On dark: logos on white tiles. | V60 case study facts |
| Date block | A big red day number above the month and year | Social only (the website lists dates as text) |

Forms, sliders, menus, pop-ups and the share button exist on the website only.

## 6. Illustration
There are three isometric line drawings: `process-tag.svg`, `process-scan.svg` and `process-verified.svg`.
- They use thin ink lines with small red accents on white. There is no fill colour, shading or gradient.
- They always appear in the order tag → scan → verified, with the words "Tag your product", "Scan NFC or QR", "See it verified".
- If a new drawing is ever commissioned, match their style: isometric, line-only, ink plus one red detail.
- `stay-tuned.svg` (a red envelope) is a website asset that is not in use today. Use it only for a newsletter message.

## 7. Photography
Real photos from real projects, in full colour: certificates being handed over, judges cupping, winners with medals, the printed certificate, the live certificate on a phone.
- **The object being verified is the subject.** Hands, certificates and a phone tapping a tag make the best pictures.
- No stock photos of people or products.
- Crop with `position` (in `a8-moment`) so faces and certificates stay in frame.
- Children (the judo photos): use only the published group photos, and never crop to one child.
- Never add filters, borders, rounded corners, shadows or stickers.
- Photos of named people appear only with their name and role, and only once the person has approved it.

## 8. Product visuals
Real app screens from case studies (`assets/projects/*/…-screens.*`, `app-*.png`), exactly as exported for the website.
- Show them **whole**, on a gray field, or full-bleed when they have their own black or white backing (`a8-screens` with `bleed: true`).
- Never crop away screens, put them in a new phone mock-up, or tilt them.
- The live certificate screenshot (`live-certificate-screen.jpg`) and the shared-link preview (`certificate-share-preview.png`) are the strongest product pictures. They show the real product in use.

## 9. Illustrative artwork
The services, industries, Hardware & Software and Industry Agnostic pages carry painterly illustrative images: a plush camel, a lava jacket, wine bottles, gemstones, a network of light (`assets/imagery/`).
- They set the mood of a topic. They are **not** products, customers or photos.
- Use one only for a post about that service or industry, never for an event or a case study.
- Never caption one as real.
- The hooded figure (`hooded-figure-code.png`) suggests a threat. Use it only for counterfeiting or fraud topics.

## 10. Iconography
- The red check (`check-red.svg`, `check-circle-red.svg`) means **verified**.
- The quote mark opens a real quote.
- Arrows are the text character `→` in Satoshi. The PNG chevrons are website interface only.
- No emoji. No other icon sets. Do not redraw icons.

## 11. Backgrounds and texture
`assets/backgrounds/` holds the website's very faint red triangle meshes and the thin triangle strip.
- Use at most one per post, behind empty space, never behind text or over a photo.
- Most posts need none. White space is the brand's texture.
- Never use gradients, glows, blurs or noise.

## 12. Voice and words
- **Plain, sure, factual.** Short sentences, no hype, no exclamation marks. British/Indian spelling.
- **Name:**
  - In text, write "Authentic8": capital A, the numeral 8, one word.
  - The wordmark alone is in capitals.
  - Never write "Authenticate8", "Authentic 8" or "A8".
- **Lines:**
  - "Authenticate Digitally from Production to Purchase"
  - "Authenticate Digitally"
  - The three steps: "Tag your product" / "Scan NFC or QR" / "See it verified"
  - The pillars: "Digitally Secure" / "Physically Verifiable"
- **State:** "Verified".
- **Actions:**
  - "Book a Demo"
  - "Read the case study"
  - "Become an Authentication Sponsor"
  - "Bring Authentic8 to your event"
  - "Protect your Brand"
  - "Change your narrative"
  - "Talk to Us"
- **Roles at events:** "Sponsor", "Organiser", "Authentication sponsor".
- **Services and industries:** exactly as in `tokens.json → words.services / industries`.
- **Facts you may state:** `tokens.json → words.facts`.
- **Quotes:** `tokens.json → words.quotes`, word for word.
- **Never:** statistics, counts, percentages, "x times", "world’s first", "unhackable", "100% secure", "counterfeit-proof", or results you have not been given.

## 13. Website and social: what differs
| | Website | Social posts |
|---|---|---|
| Wordmark | Red, in the nav and footer | Red top left (white on dark), 22 px high |
| Type sizes | Hero 76, body 17 | Display 112, text 22 or larger (a phone shows a 1080 canvas at about a third of its size) |
| Shadows | Soft card shadows on some panels | None |
| Motion | Ease `cubic-bezier(0.16, 1, 0.3, 1)`; 200 ms colour, 400–500 ms small moves, 900–1200 ms reveals; still when reduced motion is on | Still images. For a video or Reel, use the same ease and durations, one move at a time, with no bounces, spins or flashes. |
| Red | Links, the wordmark, small accents | One key word, the label square, numbers, the check |
| Labels | 14 px soft text | 22–24 px with a red square |
| Favicon | Old blue icon (legacy) | Never used |

## 14. Accessibility
- Contrast as in §2.3. Text is at least 22 px on a 1080 canvas.
- Every post has alt text: one sentence saying what the picture shows, plus the headline.
- Never put information in colour alone. A red word is still a word.
- Captions use plain words and expand acronyms the first time (NFC: near-field communication chip).
- Reels: burn in captions, and keep text inside the story safe zones.

## 15. Do not
- Recolour, stretch, outline, rotate or shadow the wordmark, or put it on a busy photo.
- Use the old blue favicon or icon as a logo.
- Use any font but Satoshi, or a weight other than 400 or 500.
- Use red as a background (except the sponsor button), or red text on gray.
- Use rounded corners, shadows, gradients, glows or emoji.
- Present illustrative artwork as a real product, client or event.
- Use a logo of a company we have not worked with, or a partner logo outside its relationship.
- Invent numbers, quotes, events, dates or results.
- Crop a person's face out of a group photo, or show children in close-up.
- Put text inside the story safe zones, or in the top or bottom bars except the frame's own.
