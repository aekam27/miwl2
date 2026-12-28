# Source-and-draft workspace

The previous Documents view showed search results separately from the editable
draft. This change puts both in one workspace on wide windows and adds a compact
Sources/Draft switch. Both draft surfaces edit the same saved session value.

Quotation insertion verifies that the result is still selected and its indexed
chunk still has the expected source hash and exact passage. It inserts a plain
text blockquote, filename, snapshot line range and SHA-256; it does not expose
the original filesystem path or call an AI provider. It preserves pending edits,
flushes them before insertion, and leaves failed saves visible/retryable.

## Earlier insertion checks

- Full suite: 181 passing tests; Ruff check/format; strict mypy on 21 modules.
- New Qt coverage: saved draft survives insertion/reopen; pending-save failure
  blocks insertion; replaced or unselected source cannot be quoted; compact
  switching preserves edits. Existing import/search failure preservation passes.
- Actual offscreen Qt captures use three fictional Markdown notes, three matching
  passages and an existing draft. The wide after view shows evidence and editing
  together; the baseline did not. No model or cloud calls were made.
- A 12-sample view-switch/render probe measured median 1.69 ms before and 0.67 ms
  after; process peak RSS was about 202 MB in each run. This is an offscreen local
  diagnostic, sensitive to warm-up and scheduling, not evidence of an app-wide
  speed improvement. The release claim is the verified workflow change.

## Check a draft before exporting

In **Documents**, choose **Check quotes** above the draft. In a compact
window choose **Draft** first. Use the list or arrow keys to inspect each
reference. **Show in draft** returns to the matching block and selects the
quoted lines. No text is rewritten. Keep the attribution in place while editing,
then check again. Review is optional and never blocks a Markdown export.

| Result | Meaning | What to do |
| --- | --- | --- |
| Exact match | The words appear on the stated lines of the imported copy. | Read the context to make sure the quotation supports your point. |
| Check wording | The copy is available but the text or line range differs. | Compare the passages and correct the draft or insert a fresh quotation. |
| Copy unavailable | No intact import matches the recorded filename and SHA-256. | Import the same version again or find and cite an updated passage. |
| Incomplete citation | A recognizable source or hash line is missing its companion, well-formed details or quotation. | Insert the passage again from Sources. |

The checker uses the text in the editor, including edits still waiting to save.
The usual autosave and export safeguards continue to apply. Closing the review
discards late results. Editing, switching sessions or changing the library
dismisses the old comparison. The last search and its selection stay available.

### What counts as a match

- A Miwl block contains consecutive lines prefixed by `> `, a blank line,
  `Source: name · lines 2–3` and `Imported snapshot SHA-256: …`. Older Miwl
  quotations use the same format. Ordinary blockquotes and citations with
  both markers removed cannot be identified. The count covers recognized
  blocks only.
- Review checks cited imports independently of the search checkboxes. It
  reconstructs each referenced copy from overlapping chunks, checks its raw
  UTF-8 hash, then compares the words on the cited lines. Windows CRLF is
  displayed as LF. Spelling marks, case and spaces matter. The original file,
  model providers and network are never accessed by review.
- A quotation may be a substring of a line. The plain-text reference stores
  no column number, so another exact excerpt on the same lines can match.
  A match says nothing about original authorship, later changes to the source
  file or the truth of the surrounding claim.
- Source excerpts are bounded. When the passages share a beginning or ending,
  the comparison can highlight the middle span. This is a reading aid.
  Review never proposes or applies a correction.

### Reproduce the example on Mac

After installation, choose a new workspace folder and a fresh launcher path.
The sample generator refuses to overwrite an existing folder.

```sh
.venv/bin/python tools/research_example.py .research-data
.venv/bin/python tools/build_mac_launcher.py --documents --data-dir .research-data
open '.build/Miwl 2.app'
```

**Check quotes** should show **2 of 3 matched**. The draft says 24 of 28
and the fictional survey says 21 of 28. Use **Show in draft**, replace only
24 with 21 and check again for **3 of 3 matched**. Export to a new Markdown
file. The normal launcher still opens Conversation when built without
`--documents`.

### December 28 verification

- All 218 tests passed on the prepared Mac, including 17 new review checks.
  Tests cover legacy quotations, overlapping chunks, Punjabi and emoji,
  CRLF, missing or replaced imports, cancellation, pending edits, session
  changes and navigation at 1380 × 900 and 960 × 640.
- `tools/verify_mac_launcher.py --documents` launched the app with a temporary
  example via LaunchServices, clicked **Check quotes** and confirmed that
  the two highlighted values were 24 and 21. The default launch check also
  passed. The launcher is ad-hoc signed and depends on the checkout and Python
  environment remaining in place.
- A separate offscreen run corrected the number, checked again, read the
  saved draft from SQLite and verified the exported Markdown bytes with
  simulated file-picker acceptance. The fixture provider adds its usual
  test label. No live model, microphone, camera or cloud account was needed.
