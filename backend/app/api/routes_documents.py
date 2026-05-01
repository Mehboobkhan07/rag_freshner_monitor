from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.document_schema import DocumentDetail, DocumentRead, DocumentUploadResponse
from app.services.document_service import (
    delete_document,
    get_document_detail,
    get_document_issue_counts,
    ingest_file,
    ingest_url,
    list_documents,
    reindex_document,
    save_upload_file,
)


router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("/upload", response_model=DocumentUploadResponse)
def upload_document(
    file: UploadFile | None = File(default=None),
    url: str | None = Form(default=None),
    title: str | None = Form(default=None),
    db: Session = Depends(get_db),
) -> DocumentUploadResponse:
    if file is None and not url:
        raise HTTPException(status_code=400, detail="Provide either a file or a URL")
    try:
        if url:
            result = ingest_url(db, url, title)
        else:
            assert file is not None
            saved_path = save_upload_file(file)
            result = ingest_file(db, saved_path, file.filename or saved_path.name, title)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return DocumentUploadResponse(
        document=result.document,
        created_new_document=result.created_new_document,
        created_new_version=result.created_new_version,
        chunks_indexed=result.chunks_indexed,
        message=result.message,
    )


@router.get("", response_model=list[DocumentRead])
def documents(db: Session = Depends(get_db)):
    return list_documents(db)


@router.get("/{document_id}", response_model=DocumentDetail)
def document_detail(document_id: str, db: Session = Depends(get_db)):
    document = get_document_detail(db, document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    return document


@router.get("/{document_id}/issues")
def document_issues(document_id: str, db: Session = Depends(get_db)):
    document = get_document_detail(db, document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    return get_document_issue_counts(db, document_id)


@router.delete("/{document_id}")
def remove_document(document_id: str, db: Session = Depends(get_db)):
    if not delete_document(db, document_id):
        raise HTTPException(status_code=404, detail="Document not found")
    return {"message": "Document archived"}


@router.post("/{document_id}/reindex", response_model=DocumentUploadResponse)
def reindex(document_id: str, db: Session = Depends(get_db)):
    try:
        result = reindex_document(db, document_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return DocumentUploadResponse(
        document=result.document,
        created_new_document=result.created_new_document,
        created_new_version=result.created_new_version,
        chunks_indexed=result.chunks_indexed,
        message=result.message,
    )
