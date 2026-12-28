# Miwl 2

A local desktop workspace for source notes, conversations and editable drafts.
Built by [Aekam](https://github.com/aekam27) with AI assistance as a modern
iteration of his final-year college project. The original
[Kivy application](https://github.com/aekam27/PythonDesktopApplicationUsing-KIVY)
remains a separate repository.

**[Download Miwl 2 for Mac](https://github.com/aekam27/miwl2/releases/download/v0.2.0/Miwl-2-0.2.0-macOS-arm64.dmg)** · [Checksums and release notes](https://github.com/aekam27/miwl2/releases/tag/v0.2.0) · [Install and verify](docs/MAC_RELEASE.md)

**0.2.0 · Apple silicon · macOS 15 or later.** Drag Miwl 2 to Applications
and eject the disk image. The app runs without a source checkout, Python
installation or terminal. This community build is ad-hoc signed and has no
Apple notarization ticket. macOS may block the download.

Open **Documents** to search local notes, write beside your sources, check
a quotation against the imported copy and export Markdown. In the fictional
example below, the survey says 21 but the draft says 24.

![Miwl highlights a discrepancy between a draft and its imported survey](docs/images/quotation-review.png)

A new workspace opens in **Test mode · No AI**. Search, quotation review,
export and local speech transcription work offline. For AI writing, configure
a running local Ollama model or opt into the cloud provider. The app never
downloads a writing model or silently switches providers.

## What works, and what has been verified

| Capability | Current behavior | Verification limits |
| --- | --- | --- |
| Writing | Saved sessions, source notes, streaming chat/refinement, summaries, paraphrases, article tasks, editable drafts and explicit Markdown export | Local Ollama/Gemma exercised with fictional notes; outputs need review |
| Composer | One input surface, multiline growth, bounded scrolling, raised Send/Write, focus/disabled states and cancellable Stop | Native Cocoa Qt synthetic fixtures at normal and compact sizes |
| Documents | Explicit UTF-8 text/Markdown import; selected-source FTS5/BM25 search; optional local selection of exact quotations; source-and-draft workspace with verified insertion and quotation review | Exact quote checks do not establish relevance, recall, completeness or semantic search quality |
| Voice | Optional local WAV transcription, explicit Mac recording, transcript review and requested system speech playback | Synthetic audio and UI tests; no claim of real microphone reliability or multilingual accuracy |
| Camera and gallery | Two independently configured MJPEG sources; optional consented local face matching; encrypted named gallery | Synthetic streams/model smoke tests and mock descriptors; no real-person accuracy or liveness validation |
| OpenAI cloud | Optional text-only provider, user-owned macOS Keychain credential and consent for each request | Mock SSE tests only; no paid-call verification; no silent cloud fallback |

The deterministic fixture is prominently labelled **Test mode / No AI**. It
demonstrates workflows without a model, network requests or credentials.
Embedding models are not included or installed; document retrieval uses keyword
search. Real sensors and cloud services are never required for the test suite.

## Run from source

The verified environment is Apple Silicon macOS, Python 3.13 and Qt 6.11.
Python 3.12+ is required. Other operating systems are not verified; recording,
speech playback and credential lookup use macOS APIs.

```sh
git clone https://github.com/aekam27/miwl2.git
cd miwl2
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-lock.txt
.venv/bin/python -m pip install --no-deps --no-build-isolation -e .
.venv/bin/python -m miwl2 --data-dir .local-data
```

A fresh workspace starts with the labelled fixture provider. Paste source notes,
choose **Summarize notes**, then open **Editable draft** to edit and copy. Chat
can refine a draft; **Write article** takes a topic and optional notes.
The Send control becomes **Stop** during a response. Stopping a response leaves
the completed saved draft intact. Source and result edits save automatically. Startup keeps a daily writing
snapshot; **Writing provider → Back up writing** creates an explicit copy.
Five plaintext writing backups are retained beside the workspace. Documents
and galleries remain separate. Older chat exchanges are omitted when needed
to fit the request budget, with a visible notice.

**Export…** in Editable draft or the Documents draft pane saves a portable UTF-8
Markdown file through the system save chooser. It preserves the draft's text,
whitespace and quotation provenance. The exported snapshot is captured after
pending edits save and when the chooser opens; later edits or session changes
do not change that snapshot. Cancellation or a failed file write leaves the
saved draft and any existing destination intact. Fixture attribution follows
the producing job, as with Copy draft. See [draft export](docs/DRAFT_EXPORT.md).

The editable installation is intentional: optional runtime tools resolve from
the checkout's `.runtime` directory. A source-backed Mac launcher is available:

```sh
.venv/bin/python tools/build_mac_launcher.py
open '.build/Miwl 2.app'
```

That optional development launcher depends on the prepared checkout. The
[standalone build](docs/MAC_RELEASE.md) has a separate packaging process and
bundles the required runtime files.

With no `--data-dir`, Qt chooses the platform application-data directory
(`~/Library/Application Support/Aekam/Miwl 2` on macOS). One process can open a
workspace at a time. Keep private workspaces outside version control.

### Research with local sources

Open **Documents**, import text or Markdown files, and choose the sources to
search. A passage normally needs to match every keyword. Choose **Match any
keyword** to find passages containing at least one of your search terms.
Press Return in the search field or choose **Search selected sources**.

Punjabi search keeps spelling marks significant. `ਪਤਾ` and `ਪੱਤਾ` find different
words. Either Unicode spelling of `ਖ਼ਬਰ` or `ਖ਼ਬਰ` finds both dotted forms, while
`ਖਬਰ` finds the undotted form. Quotations keep the characters in the imported file.

Wide windows show sources beside the current editable draft. In a compact
window, use **Sources** and **Draft** to switch between the two views.
**Insert quotation in draft** adds the passage at the insertion point with
its source filename, line range and imported snapshot SHA-256. Existing text
is retained, including selected text. The same session autosave and failure
guards apply in both draft views.

When the local model selects two quotations from one passage, each result
opens and inserts the text at its own verified character range.

**Check quotes** compares the current draft with the cited imports on this Mac.
It opens on the first quotation that needs attention. Compare the highlighted
words, use **Show in draft** to select the passage, edit it and check again
before exporting. This also works after reopening a session with no sources
selected for search. Only insertion requires a selected search result.

Try a fictional example in a **new** folder. One of its three quotations
contains a changed survey number. These commands leave other workspaces alone.

```sh
.venv/bin/python tools/research_example.py .research-data
.venv/bin/python -m miwl2 --data-dir .research-data --documents
```

The references are plain text. A match means the wording occurs on the cited
lines of the imported copy. It cannot establish relevance, verify a claim or
detect changes to the file on disk. See [quotation review](docs/RESEARCH_WORKSPACE.md)
for the supported format, limits and Mac launcher instructions.

### Optional local Ollama

Install Ollama from its [official source](https://ollama.com/download).
Review the model's current terms before downloading it. Configure a loopback
HTTP endpoint such as `http://127.0.0.1:11434` and an installed local model such
as `gemma3:4b` in the provider popup. Miwl accepts loopback Ollama endpoints and
rejects model names marked as cloud. Writing is limited to one job, bounded
input/output and a 4096-token context; large-document synthesis is future work.

The Git tree contains no weights. The Mac download includes Whisper base,
YuNet and SFace with their local runtimes. See [runtime setup](docs/OPTIONAL_RUNTIMES.md)
for provenance, pinned hashes and source-install instructions. The supplied `start_local_runtime.sh` is for an
optional project-local `Ollama.app`; it is not an installer.

### Optional OpenAI cloud text

In **Keychain Access**, create your own generic password item:

- Item name: `org.aekam.miwl2.openai`
- Account: `Miwl 2`
- Password: your own API key; never put it in this repository or a `.env` file.

Choose **Cloud · OpenAI**, the fixed `https://api.openai.com/v1` endpoint and a
Chat Completions model enabled for your account. Confirm the disclosure checkbox
for each Send, writing operation or Retry. That request's notes, draft and
relevant conversation can leave the Mac; provider billing applies, including
potential charges after cancellation. The key is looked up only for an explicit
authorized request and is not saved to the workspace database.

Cloud document grounding and voice-transcript transmission are disabled. Images,
camera frames and biometric payloads are not sent through this adapter. There
is no live cloud model discovery, price estimate or cloud accuracy claim.

## Test and develop

```sh
.venv/bin/python -m pytest -q
.venv/bin/ruff check src tests tools
.venv/bin/ruff format --check src tests tools
.venv/bin/mypy
```

Version 0.2.0 has **222 passing tests**. Ruff checks and formatting pass,
as does strict mypy across 25 source modules. Tests use temporary workspaces and synthetic
loopback servers; environments that prohibit localhost socket binds must allow
those fixture servers. Tests do not require microphones, cameras, actual API
keys, paid calls or model weights. See [verification scope](docs/VERIFICATION.md).

`tools/` contains optional synthetic visual checks and explicit local-model
benchmarks. Benchmark scripts are opt-in and are not part of the default test
suite. `native/` contains the optional Swift recording helper source. Generated
previews and temporary QA data are ignored by Git.

## Privacy and appropriate use

Writing sessions and imported document copies are **plaintext SQLite**, not an
encrypted vault. The optional gallery encrypts face descriptors and names with
a passphrase; this does not encrypt writing sessions. The application is a
single-user workspace, not a multi-tenant service.

Import only files you choose. Use camera streams you own or are explicitly
authorized to access. Enroll only consenting adults who understand storage,
matching and deletion. A suggested face match is uncertain similarity evidence,
never authentication or a basis for consequential decisions. Unknown and
uncertain results are expected. See [privacy and safety boundaries](docs/PRIVACY_AND_SAFETY.md).

## License

[MIT](LICENSE) covers original Miwl 2 source, tests, documentation and included
project branding assets to the extent of the project's rights. It does not
relicense Qt/PySide, other dependencies, optional model weights or Apple system
components. The repository contains no dependency binaries or model weights.
The Mac app uses Qt, PySide and Shiboken under LGPLv3. See [third-party
notices](THIRD_PARTY_NOTICES.md) for library licenses and corresponding sources.
