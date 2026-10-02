from __future__ import annotations

import re


class TextCleaner:
    """Cleans and normalises raw Wikipedia text."""

    def clean(self, raw_text: str) -> str:
        """Return readable plain text while preserving section headings.

        The Kaggle files are already mostly cleaned, so this method deliberately
        avoids aggressive rewriting.  In particular, headings are retained for
        :class:`~src.corpus.chunker.DocumentChunker` to use as metadata.
        """
        if not isinstance(raw_text, str):
            raise TypeError("raw_text must be a string")

        text = raw_text.replace("\ufeff", "").replace("\r\n", "\n").replace("\r", "\n")

        text = re.split(
            r"(?im)^\s*==\s*(?:references|external links|see also|notes|further reading)\s*==\s*$",
            text,
            maxsplit=1,
        )[0]

        text = re.sub(r"<[^>]+>", " ", text)
        text = re.sub(r"\{\{[^{}]*\}\}", " ", text)
        text = re.sub(r"\[\s*(?:citation needed)[^\]]*\]", " ", text, flags=re.I)
        text = re.sub(r"\[\s*\d+(?:\s*[-,]\s*\d+)*\s*\]", "", text)

        cleaned_lines: list[str] = []
        for line in text.split("\n"):
            line = re.sub(r"[ \t]+", " ", line).strip()
            if line:
                cleaned_lines.append(line)

        return "\n\n".join(cleaned_lines).strip()
