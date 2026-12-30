"""Make readable copies of the saved Docling documents without rerunning PDF conversion."""

from docling_core.types.doc import DoclingDocument

from policy_mcp.documents import CONVERTED_DIR


def main() -> None:
    sources = sorted(CONVERTED_DIR.glob("*.json"))
    if not sources:
        raise SystemExit("No Docling JSON files found. Run make convert_pdfs first.")

    output_dir = CONVERTED_DIR.parent / "markdown"
    output_dir.mkdir(exist_ok=True)
    for source in sources:
        document = DoclingDocument.load_from_json(source)
        sections = [f"# [{source.stem}](../documents/{source.stem}.pdf)"]
        for number in sorted(document.pages):
            text = document.export_to_markdown(page_no=number, compact_tables=True)
            sections.append(f"## PDF page {number}")
            sections.append(text or "*Docling extracted no body content for this page.*")

        output = output_dir / source.with_suffix(".md").name
        output.write_text("\n\n".join(sections) + "\n", encoding="utf-8")
        print(f"Saved {output.name} ({len(document.pages)} pages)")


if __name__ == "__main__":
    main()
