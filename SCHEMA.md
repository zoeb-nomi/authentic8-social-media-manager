# Workspace and Drive structure (v1.0)

```
Authentic8 Social/
  00_Config/     strategy.md (what the channels are for), brand.md, peers.md, hooks.md, ledger.md (what works per channel, with evidence), channels.md (what goes where and how the story changes), learned.md (standing rules from feedback), settings.json, kits/<name>/ (optional extra kits from designers)
  01_Calendar/   calendar.json  calendar.md  calendar-rows.json (the table written to the shared Google Sheet)
  02_Inbox/      sound/ (example reels kept for their sound)   _unzipped/<stamp>/ (a zip given to intake)   <event>/<YYYY-MM-DD_HHMM>/raw/*  intake.json  contact-sheet-N.jpg
  03_Library/    <event>/event.json  manifest.json  clean/  portrait/  square/  story/  video/
  04_Posts/      <YYYY-MM-DD_HHMM>_<slug>/   and   _drafts/<slug>/  (undated)
                 post.json  caption.txt  portrait/  square/  story/  linkedin-carousel.pdf  reel.mp4  reel-review-with-sound.mp4  reel-cover.jpg  reel-cover-grid.jpg  reel-frames.jpg  stories/  stories-plan.md  stories-preview.jpg  captions-by-channel.md  posting-sheet.json
  05_Research/   <YYYY-MM-DD>_<topic>.md   <YYYY-MM-DD>_outliers_<topic>.json
  99_Log/        runs.jsonl
```

A dated post folder is named by when it goes out, so the folder list is the schedule.

## calendar.json slot
`id, post_at, event, kind (announce|live|recap|thanks|passive), channels[], note, open_reason`

## event.json (one per event, written after the photos are seen)
`slug, name, date, city, venue, organiser, kit, authentic8_role, partners[], results[], facts[{n, text, source}]`
Fact sources: `photo:<id>`, `person`, `kit`, `web:<url>`.

## intake.json (one per upload)
`batch, event, received_at, uploaded_by, note, finished, files[]`
File, from the script: `id, file, original_name, stem, sha, kind, usable, role (Live Photo clips: "motion for reels"), reject_reason, duplicate_of, similar_to[], live_photo_of, w, h, sharpness, brightness, faces[], script_focus, dhash` (video: `seconds, has_audio`)
File, from Claude: `people[], scene, tags[], quality_note, best_for[], focus, focus_from, subject_box, is_document`

## manifest.json (the event's reusable library)
`assets[]`: tagged fields plus `batch, clean, crops{portrait,square,story}, crop_warnings{}, used_in[]` (video: `file, seconds, has_audio`)

## post.json
`id, slot_id, event, post_at (null for a draft), timezone, test, channels[], format, kit, status, open_reason, why, research_refs[], hook, hooks_drafted[], caption, hashtags[], hashtags_basis, alt_text[] (one per tile), tiles[{template, out, data, theme?, sizes?}], claims[{line, source}], captions{instagram, linkedin, youtube_title, youtube_description, facebook}, reel{beat (seconds per beat), scenes[{photo|clip|card, seconds | beats, move, zoom, zoom_from, focus[x,y], text, kicker, accent, text_at, plate, cut, sound}], fade, bpm, bed, music?, keep_audio, room_tone (default true), sound{file, start, name} | sound{own: true, why}, cover{card|photo|at, kicker, text, accent, text_at (default grid), plate}}, sound_note, collab_note, published{<channel>: {state, url, at}}, stories{frames[{photo|clip|card, text, sticker{type, question, options[], place, why}}], audio}, tiles[].by_size{}, review_notes, missing_fields{}, media[], check{at, ok, problems[], blocks_approval[]}, feedback[{at, by, text, round, done}], history[]`

Status: planned, draft, in_review, changes_requested, approved, scheduled, posted. `approved` needs a posting date and no placeholders.

## outliers file (research evidence)
Input the agent writes: `[{account, url, type, caption, likes, comments, views, at}]`.
Output: `accounts[{account, posts, median_engagement, enough_posts}], by_format{}, hashtags{posts_without_any, posts_with_some, used_by_two_or_more_accounts[]}, outliers[{account, url, type, multiple, opening_line, tags}], weak_evidence`

## The shared home
The workspace lives in the team's Google Drive folder "Authentic8 Social": `workspace.zip` (written by `pack`, opened by `unpack`), the finished post folders under `04_Posts/`, and the Google Sheet "Authentic8 content calendar" (columns: Date, Time (IST), Post, Format, Channels, Status, Event, Hook, Waiting on, Published, Folder). The manager reads these at opening and updates them at closing, through the Composio connector. With no Drive connection, a packed workspace attached to the chat stands in.

## The inbox on Drive: how people add material
One folder per event inside `02_Inbox`, named `YYYY-MM-DD Event name, City` (the date of the event). Drop the photos and clips in as they are: any file names, any number, originals rather than WhatsApp-forwarded copies where possible. Optional `notes.txt` in the same folder: organiser, results and winners with names spelled right, partners and sponsors to credit, anything that must not be shown, a link. The manager moves the folder into `02_Inbox/_done` at closing, once the workspace holding those files is saved to Drive. That is the whole rule.

## The log
`99_Log/runs.jsonl`: one line per command run (command, post, ok, seconds, version) and one per `note` (kind, text, post, by). Note kinds: request, proposal, go_ahead, decision, sound, check, approval, feedback, posted, problem, learning. `outbox` writes one zip for Drive: `posts/<post folder>/<finished files>`, `calendar-rows.json`, `log-rows.json`, `OUTBOX.json`. `calendar` writes `01_Calendar/log-rows.json` for the "Log" tab of the calendar sheet (When, What happened, Post, Detail, By, Version).

## posting-sheet.json (written by `publish`)
`post, post_at, channels{<channel>: {kind, file|files, caption|text|title|description, by_hand_after[] | by_hand}}`. `publish --done <channel> --url .. --state posted|scheduled|handed-over` records the result.
