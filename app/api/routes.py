import logging
from uuid import UUID, uuid4
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, HTTPException, Header
from pydantic import BaseModel, Field
from app.core.config import get_settings
from app.rag.workflow import ask
from app.rag.vectorstore import add_documents
from app.services.ingestion import load_file, chunk_documents, SUPPORTED
from app.services.audit import write_audit
from fastapi import Query
from fastapi import Request, Depends
from pydantic import SecretStr

from app.core.security import (
    limiter,
    require_session,
    verify_demo_password,
    verify_admin_key,
)

from app.services.conversations import (
    list_conversations,
    get_conversation,
    delete_conversation,
)

settings = get_settings()
router = APIRouter(prefix="/api")
logger = logging.getLogger(__name__)

class ChatRequest(BaseModel):
    question: str = Field(
        min_length=2,
        max_length=3000
    )

    conversation_id: UUID | None = None

class ChatResponse(BaseModel):
    conversation_id: UUID
    answer: str
    source_used: str
    trace: list[str]
    citations: list[dict]
    rewritten_query: str
    contextualized_question: str

@router.get("/health")
def health():
    return {"status":"ok", "service": settings.app_name}


class LoginRequest(BaseModel):
    password: SecretStr


@router.post("/auth/login")
@limiter.limit("5/minute")
def login(request: Request, payload: LoginRequest):

    if not verify_demo_password(
        payload.password.get_secret_value()
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid password"
        )

    request.session.clear()
    request.session["authenticated"] = True

    return {"authenticated": True}


@router.get("/auth/session")
def session_status(request: Request):

    return {
        "authenticated": (
            request.session.get("authenticated") is True
        )
    }


@router.post("/auth/logout")
def logout(request: Request):

    request.session.clear()

    return {"authenticated": False}



@router.post(
    "/chat",
    response_model=ChatResponse,
    dependencies=[Depends(require_session)]
)
@limiter.limit("5/minute")
def chat(request: Request, payload: ChatRequest):

    conversation_id = (
        payload.conversation_id or uuid4()
    )

    try:
        result = ask(
            question=payload.question,
            conversation_id=str(conversation_id)
        )

        write_audit(
            payload.question,
            result["source_used"],
            result.get("trace", [])
        )

        return ChatResponse(
            conversation_id=conversation_id,
            answer=result["answer"],
            source_used=result["source_used"],
            trace=result.get("trace", []),
            citations=result.get("citations", []),
            rewritten_query=result.get(
                "current_query",
                payload.question
            ),
            contextualized_question=result.get(
                "contextualized_question",
                payload.question
            )
        )

    except Exception as e:
        logger.exception("Chat request failed")

        raise HTTPException(
            status_code=500,
            detail="Unable to process your request. Please try again."
        ) from e



@router.post(
    "/ingest",
    dependencies=[Depends(require_session)]
)
async def ingest(file: UploadFile = File(...), x_admin_key: str = Header(default="")):
    verify_admin_key(x_admin_key)
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in SUPPORTED:
        raise HTTPException(status_code=400, detail=f"Supported: {', '.join(sorted(SUPPORTED))}")
    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    dest = upload_dir / Path(file.filename).name
    dest.write_bytes(await file.read())
    docs = load_file(dest)
    chunks = chunk_documents(docs)
    ids = add_documents(chunks)
    return {"message": "Document indexed", "file": dest.name, "chunks": len(chunks), "ids_created": len(ids)} 



@router.get(
    "/conversations",
    dependencies=[Depends(require_session)]
)
def conversations(
    limit: int = Query(default=50, ge=1, le=100)
):
    return {
        "conversations": list_conversations(
            limit=limit
        )
    }


@router.get(
    "/conversations/{conversation_id}",
    dependencies=[Depends(require_session)]
)
def conversation_detail(conversation_id: UUID):

    conversation = get_conversation(
        str(conversation_id)
    )

    if conversation is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    return conversation


@router.delete(
    "/conversations/{conversation_id}",
    dependencies=[Depends(require_session)]
)
def remove_conversation(conversation_id: UUID):

    deleted = delete_conversation(
        str(conversation_id)
    )

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    return {
        "message": "Conversation deleted",
        "conversation_id": str(conversation_id)
    }
