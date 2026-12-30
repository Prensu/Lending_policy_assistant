"""Reads the policy PDFs with Docling and saves the result as JSON.

Docling is slow, so we run this once. Everything else reads the JSON files.
"""

from collections.abc import Iterator

from docling.backend.docling_parse_backend import (
    ThreadedDoclingParseDocumentBackend,
    ThreadedDoclingParsePageBackend,
)
from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions
from docling.document_converter import DocumentConverter, PdfFormatOption
from docling_core.types.doc.page import TextCell

from policy_mcp.documents import (
    CONVERTED_DIR,
    DOCUMENTS,
    DOCUMENTS_DIR,
    converted_file,
)


def in_reading_order(words: list[TextCell]) -> list[TextCell]:
    """Sort words from top to bottom, then left to right."""
    rows: list[list[TextCell]] = []
    for word in sorted(words, key=lambda word: word.rect.to_bounding_box().b):
        bottom = word.rect.to_bounding_box().b
        # Words less than 3 points apart in height are on the same line.
        if rows and bottom - rows[-1][0].rect.to_bounding_box().b < 3:
            rows[-1].append(word)
        else:
            rows.append([word])

    ordered = [
        word
        for row in rows
        for word in sorted(row, key=lambda word: word.rect.to_bounding_box().l)
    ]
    # Docling joins words by their index, so we number them in the new order.
    for index, word in enumerate(ordered):
        word.index = index
    return ordered


class ReadingOrderBackend(ThreadedDoclingParseDocumentBackend):
    """Docling's PDF reader, with the words put in the right order.

    The bank's name was added to these PDFs last, so Docling would move it to
    the end of each paragraph: "the valuator of is needed. Halden".
    """

    def iter_pages(self) -> Iterator[ThreadedDoclingParsePageBackend]:
        """Give Docling each page after we fix the order of its words."""
        for page in super().iter_pages():
            content = page.get_segmented_page()
            if content:
                content.word_cells = in_reading_order(content.word_cells)
                # Whole lines hide the gap where the name belongs, so we give
                # Docling single words instead.
                content.textline_cells = content.word_cells
            yield page


def convert_pdfs() -> None:
    """Convert every PDF in our list and save each one as a JSON file."""
    # do_ocr=False: our PDFs contain real text, so we don't need to read images.
    options = PdfFormatOption(
        pipeline_options=PdfPipelineOptions(do_ocr=False),
        backend=ReadingOrderBackend,
    )
    converter = DocumentConverter(format_options={InputFormat.PDF: options})
    CONVERTED_DIR.mkdir(exist_ok=True)

    for document in DOCUMENTS:
        print(f"Reading {document.file}...")
        result = converter.convert(DOCUMENTS_DIR / document.file)
        result.document.save_as_json(converted_file(document.file))


if __name__ == "__main__":
    convert_pdfs()
