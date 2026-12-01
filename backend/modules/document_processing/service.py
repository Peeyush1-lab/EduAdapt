"""Document text extraction, cleaning, chunking and topic identification."""
import os
import re
from collections import Counter
from typing import List, Tuple

from fastapi import HTTPException, UploadFile
from sqlalchemy.orm import Session

from config import settings
from shared.models.models import Document, DocumentChunk, Topic

STOPWORDS = set(
    """a an the and or but if then else when while of to in on at by for with about against between into through
    during before after above below from up down out off over under again further once here there all any both each
    few more most other some such no nor not only own same so than too very can will just should now is are was were
    be been being have has had do does did this that these those it its they them their we our you your he she his her
    as which who whom what also may might must shall would could""".split()
)


def validate_upload(file: UploadFile, content: bytes) -> str:
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=415, detail="Unsupported format. Upload a PDF or DOCX file.")
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")
    if len(content) > settings.MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(status_code=413, detail=f"File exceeds {settings.MAX_UPLOAD_MB} MB limit")
    return ext


def extract_pdf(path: str) -> List[Tuple[int, str]]:
    import fitz  # PyMuPDF

    pages = []
    with fitz.open(path) as pdf:
        for i, page in enumerate(pdf, start=1):
            pages.append((i, page.get_text("text")))
    return pages


def extract_docx(path: str) -> List[Tuple[int, str]]:
    import docx  # python-docx

    d = docx.Document(path)
    parts = [p.text for p in d.paragraphs if p.text.strip()]
    for table in d.tables:
        for row in table.rows:
            parts.append(" | ".join(c.text.strip() for c in row.cells))
    # DOCX has no fixed pages; group ~3000 characters per pseudo-page for reference
    text = "\n".join(parts)
    size = 3000
    return [(i // size + 1, text[i:i + size]) for i in range(0, len(text), size)] or [(1, "")]


def clean_text(text: str) -> str:
    text = text.replace("­", "").replace("\r", "\n")
    text = re.sub(r"-\n(\w)", r"\1", text)          # de-hyphenate line breaks
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def chunk_pages(pages: List[Tuple[int, str]], size: int, overlap: int) -> List[Tuple[int, str]]:
    """Sentence-aware chunking that keeps the page number each chunk starts on."""
    chunks: List[Tuple[int, str]] = []
    for page_no, raw in pages:
        text = clean_text(raw)
        if not text:
            continue
        sentences = re.split(r"(?<=[.!?])\s+|\n\n", text)
        current = ""
        for s in sentences:
            if len(current) + len(s) + 1 > size and current:
                chunks.append((page_no, current.strip()))
                current = current[-overlap:] + " " + s if overlap else s
            else:
                current = f"{current} {s}".strip()
        if current.strip():
            chunks.append((page_no, current.strip()))
    return chunks


def top_keywords(text: str, n: int = 6) -> List[str]:
    words = re.findall(r"[A-Za-z][A-Za-z\-]{3,}", text.lower())
    counts = Counter(w for w in words if w not in STOPWORDS)
    return [w for w, _ in counts.most_common(n)]


def identify_topics(chunks: List[Tuple[int, str]], group: int = 4) -> List[Tuple[str, List[str], List[int]]]:
    """Group consecutive chunks and name each group from its dominant keywords.
    Returns (topic_name, keywords, chunk_indices)."""
    topics = []
    for start in range(0, len(chunks), group):
        idxs = list(range(start, min(start + group, len(chunks))))
        text = " ".join(chunks[i][1] for i in idxs)
        kws = top_keywords(text)
        name = " / ".join(k.title() for k in kws[:2]) if kws else f"Section {start // group + 1}"
        topics.append((name, kws, idxs))
    return topics


def process_document(db: Session, doc: Document) -> Document:
    doc.status = "processing"
    db.commit()
    try:
        pages = extract_pdf(doc.stored_path) if doc.file_type == "pdf" else extract_docx(doc.stored_path)
        chunks = chunk_pages(pages, settings.CHUNK_SIZE, settings.CHUNK_OVERLAP)
        if not chunks:
            raise ValueError("No extractable text found in the document")
        for name, kws, idxs in identify_topics(chunks):
            topic = Topic(document_id=doc.id, name=name, keywords=", ".join(kws))
            db.add(topic)
            db.flush()
            for i in idxs:
                page_no, text = chunks[i]
                db.add(DocumentChunk(
                    document_id=doc.id, topic_id=topic.id, chunk_index=i, page_number=page_no, text=text,
                ))
        doc.status = "processed"
        doc.error_message = None
    except Exception as exc:  # noqa: BLE001 - recorded on the document for the teacher to see
        db.rollback()
        doc = db.get(Document, doc.id)
        doc.status = "failed"
        doc.error_message = str(exc)[:500]
    db.commit()
    db.refresh(doc)
    return doc
