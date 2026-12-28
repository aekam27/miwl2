"""Create a fresh, isolated Miwl workspace with a fictional quotation to check."""

from __future__ import annotations

import argparse
from pathlib import Path

from miwl2.citation_review import quotation_block
from miwl2.documents import DocumentIndex
from miwl2.storage import Store

EXAMPLES = (
    (
        "Reading room.md",
        "Opening hours",
        "The library added two evening sessions each week during the six-week pilot.",
        "The trial ran during exam season. There was no comparison site.",
    ),
    (
        "Reader survey.md",
        "Fictional reader survey",
        "21 of the 28 respondents said the new hours saved them time.",
        "The other seven reported no change. Twelve readers did not return the survey.",
    ),
    (
        "Field notes.md",
        "Notes from the service desk",
        "Most late arrivals came in the first half hour after the old closing time.",
        "We collected arrival times only on Tuesdays and Thursdays.",
    ),
)


def create_example(directory: Path) -> None:
    # Refuse even an empty existing directory so a real workspace cannot be overwritten.
    directory.mkdir(mode=0o700, parents=True, exist_ok=False)
    store = Store(directory / "workspace.sqlite3")
    index = DocumentIndex(directory / "documents.sqlite3")
    session = store.create_session()
    store.rename(session, "Cedar Library • Sample review")
    store.update_source(
        session,
        "This fictional draft contains one transcription error.\n\n"
        "Open Documents and choose Check quotes. Compare the survey numbers, "
        "then use Show in draft to find the quotation. Change just the number, "
        "keep the source details and check again.\n\n"
        "You can export the corrected draft as Markdown. Everything in this example "
        "works in Test mode without a model.",
    )
    draft = "# Evening hours at Cedar Library\n\nFictional research example"
    for name, title, sentence, context in EXAMPLES:
        path = directory / name
        path.write_text(f"{title}\n{sentence}\n{context}\n", encoding="utf-8")
        identifier = index.import_file(path)
        chunk = index.search(" ".join(sentence.split()[-3:]), (identifier,))[0]
        row = chunk.display(sentence)
        quote = quotation_block(
            name, row["lineStart"], row["lineEnd"], chunk.source_sha256, sentence
        )
        draft += quote.replace("> 21 of the", "> 24 of the")
    store.update_result(session, draft)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="A new folder for the example")
    create_example(parser.parse_args().directory.absolute())
