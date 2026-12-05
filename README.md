# Authentic8 Social Media Manager

A Claude skill that runs Authentic8's social media from a chat: keeps a shared content calendar, takes event photos and clips or a plain request, decides what to post on five channels, makes posts, carousels, reels and stories in the brand kits, checks them, and posts on approval through Composio.

- `SKILL.md`: how the manager thinks and works. Judgement lives here.
- `SCHEMA.md`: the workspace folder (mirrors the team's Drive folder) and its files.
- `scripts/a8.py`: the tools (intake, clean, crop, render tiles, render reels, plan, pack).
- `scripts/peer_research.py`, `scripts/sound_research.py`: peer and sound research, run inside the Composio workbench.
- `scripts/bridge.py`: carries files between the chat's computer and Drive or the posting tools (workbench script; `a8.py push` / `pull` on the chat side).
- `config/`: social strategy, channel notes, brand notes, peer accounts, hook patterns, the learnings ledger.
- `kits/`: the designers' HTML kits (`a8` house kit, `v60` Brewers Cup kit), trimmed.

## Install
Zip this folder as `authentic8-social-media-manager/` and upload it in Claude, Customize, Skills.

## Status
v0.9 (proof of concept; first full run from a Drive inbox folder done on 6 Dec 2026). Built: shared home on Google Drive with a live calendar in a Google Sheet, probing and placing a request against the strategy, director / editor / checker roles, sound chosen before a reel is cut (`beats`), statics, carousels, reels, stories, per-channel captions, posting sheet and posting on approval through Composio (Instagram, LinkedIn, YouTube Shorts, Facebook; WhatsApp and Instagram stories by hand).
Limits: a trending sound cannot be attached through the connector, so a person adds the named sound in the app. Only Facebook and YouTube can hold a future date; the rest go out when the manager is next opened.

Nothing is posted without a person's yes on that post.
