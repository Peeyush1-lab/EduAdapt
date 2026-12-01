import os
import uuid
from typing import List

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from config import settings
from database import get_db
from modules.document_processing import service
from shared.models.models import Document, DocumentChunk, User
from shared.schemas.schemas import ChunkOut, DocumentOut
from shared.utilities.security import require_teacher

router = APIRouter(prefix="/api/documents", tags=["Documents"])


def _own_document(db: Session, doc_id: int, user: User) -> Document:
    doc = db.get(Document, doc_id)
    if not doc or doc.owner_id != user.id:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


@router.post("/upload", response_model=DocumentOut, status_code=201)
async def upload(file: UploadFile = File(...), user: User = Depends(require_teacher), db: Session = Depends(get_db)):
    content = await file.read()
    ext = service.validate_upload(file, content)
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    stored = os.path.join(settings.UPLOAD_DIR, f"{uuid.uuid4().hex}{ext}")
    with open(stored, "wb") as fh:
        fh.write(content)
    doc = Document(
        owner_id=user.id, filename=os.path.basename(file.filename), stored_path=stored,
        file_type=ext.lstrip("."), size_bytes=len(content),
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return service.process_document(db, doc)


@router.get("", response_model=List[DocumentOut])
def list_documents(user: User = Depends(require_teacher), db: Session = Depends(get_db)):
    return db.query(Document).filter_by(owner_id=user.id).order_by(Document.created_at.desc()).all()


@router.get("/{doc_id}", response_model=DocumentOut)
def get_document(doc_id: int, user: User = Depends(require_teacher), db: Session = Depends(get_db)):
    return _own_document(db, doc_id, user)


@router.get("/{doc_id}/chunks", response_model=List[ChunkOut])
def get_chunks(doc_id: int, user: User = Depends(require_teacher), db: Session = Depends(get_db)):
    _own_document(db, doc_id, user)
    return db.query(DocumentChunk).filter_by(document_id=doc_id).order_by(DocumentChunk.chunk_index).all()


@router.delete("/{doc_id}", status_code=204)
def delete_document(doc_id: int, user: User = Depends(require_teacher), db: Session = Depends(get_db)):
    doc = _own_document(db, doc_id, user)
    path = doc.stored_path
    db.delete(doc)
    db.commit()
    if os.path.exists(path):
        os.remove(path)
