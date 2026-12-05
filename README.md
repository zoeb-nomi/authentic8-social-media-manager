# Authentic8 Social Media Manager

A Claude skill that runs Authentic8's social media from a chat: takes event photos and clips, uses what is known to work on each channel, plans and makes posts, carousels and reels in the brand kits, and stores them by posting date.

- `SKILL.md`: how the manager thinks and works. Judgement lives here.
- `SCHEMA.md`: the workspace folder (mirrors the team's Drive folder) and its files.
- `scripts/a8.py`: the tools (intake, clean, crop, render tiles, render reels, plan, pack).
- `scripts/peer_research.py`: peer research, run inside the Composio workbench.
- `config/`: brand notes, peer accounts, hook patterns, the learnings ledger.
- `kits/`: the designers' HTML kits (`a8` house kit, `v60` Brewers Cup kit), trimmed.

## Install
Zip this folder as `authentic8-social-media-manager/` and upload it in Claude, Customize, Skills.

## Status
v0.6. Built: photos to statics and carousels, research and planning, feedback and standing rules, reels from clips and stills, Instagram stories with a sticker plan, per-channel captions, carry-over between chats.
Not built yet: Google Drive sync, scheduling and posting through Composio, handover on the team's Claude.

Nothing here posts anywhere. Publishing stays a person's action.
