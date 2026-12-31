from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter

from ams_ai.domain import Document, Passage

# Increase this when the rules below change. All documents are then cut and embedded again.
CHUNKING_VERSION = 1
MAX_LENGTH = 1500
OVERLAP = 200

by_heading = MarkdownHeaderTextSplitter([("#", "title"), ("##", "section")])
by_length = RecursiveCharacterTextSplitter(chunk_size=MAX_LENGTH, chunk_overlap=OVERLAP)


def split(document: Document) -> list[Passage]:
    """One passage for each section of a Markdown document. Only long sections are cut further."""
    sections = by_heading.split_text(document.text)
    return [
        Passage(
            document_id=document.id,
            title=document.title,
            section=part.metadata.get("section", ""),
            text=part.page_content,
        )
        for part in by_length.split_documents(sections)
    ]
