# Portable Markdown drafts

Miwl previously offered clipboard copy and writing-workspace backup, but no
single-draft file export. **Export…** now appears in Editable draft and the
Documents research draft pane. It opens the platform save chooser for `.md` or
`.markdown`, with its standard overwrite confirmation enabled.

## Behavior

- Both pending editors must save before the chooser opens. Failed persistence
  keeps edits visible and blocks export of a stale saved draft.
- Export captures the saved draft and session title when the chooser opens.
  Later changes, including a session switch, cannot substitute different text.
- UTF-8 output retains all original whitespace, Unicode and plain-text quotation
  provenance. No metadata, original source path, conversation or source notes
  are added. The same conservative fixture attribution as Copy draft is prepended
  when appropriate, without duplicating an existing label.
- The destination is an absolute local Markdown file. Non-local URLs, query or
  fragment URLs, directories and symbolic links are rejected.
- QSaveFile writes a temporary file and commits the complete result atomically.
  Direct-write fallback is disabled, so failure cannot truncate an existing file.
- Cancel, preparation failure and write failure have visible status; retry is
  explicit. Export does not change the draft, add a message or invoke a model.

## Verification — November 4 local checkpoint

The complete suite passes **192 tests**, with Ruff check/format and strict mypy
across 22 source modules. Eleven export checks cover Unicode/provenance byte
preservation, existing-file replacement, injected partial-write/commit failures,
invalid destinations, cancellation, late acceptance after edits/session changes,
pending-save failure, attribution-read failure and fixture labeling after a
provider switch. Both draft surfaces exercise the shared workflow.

`tools/verify_draft_export.py` opens real Qt views with a disposable fictional
Markdown source, inserts its indexed quotation, simulates file-chooser acceptance
to a temporary target, and verifies the exported bytes and unchanged saved draft.
Wide and compact screenshots show the new controls and successful export status.
The verification run used offscreen Qt with no QML warnings, model or network.

```sh
QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software PYTHONPATH=src \
  .venv/bin/python tools/verify_draft_export.py --output evidence/draft-export
```

## Limits

This is plain Markdown, not PDF/DOCX, a rendered preview, a citation manager or a
workspace backup. Citation text still refers to the imported source snapshot.
Export uses the normal persistence guard; it is not a recovery path for edits
that cannot be saved. Selecting and copying text remains available for recovery.
An explicitly chosen cloud-synced folder may be synchronized by other software;
Miwl makes no upload request. Native OS chooser gestures/overwrite prompts,
unusual/network filesystems and fresh-machine distribution are not validated by
the offscreen fixture. No signed or public binary release was produced.
