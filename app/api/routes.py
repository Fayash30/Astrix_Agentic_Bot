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
from google.genai.errors import APIError
from app.core.retry import TRANSIENT_STATUS_CODES
from fastapi import Request, Depends
from pydantic import SecretStr
from starlette.concurrency import run_in_threadpool
from threading import Lock
from app.core.security import (
    require_owner,
    current_owner,
)

from app.services.access import (
    can_access,
    claim_conversation,
    consume_guest_question,
    remaining_questions,
)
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
operation_lock = Lock()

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

    request.session.update({
        "authenticated": True,
        "role": "owner",
        "owner_id": "owner",
    })

    return {
        "authenticated": True,
        "role": "owner",
    }


@router.post("/auth/guest")
@limiter.limit("3/minute")
def guest_login(request: Request):

    if not settings.guest_access_enabled:
        raise HTTPException(
            status_code=403,
            detail="Guest access is disabled"
        )

    if request.session.get("authenticated") is True:

        role = request.session.get("role")

        if role == "owner":
            return {
                "authenticated": True,
                "role": "owner",
            }

        if role == "guest" and request.session.get("owner_id"):
            return {
                "authenticated": True,
                "role": "guest",
                "remaining_questions": remaining_questions(
                    request.session["owner_id"]
                ),
            }

    guest_id = str(uuid4())

    request.session.clear()

    request.session.update({
        "authenticated": True,
        "role": "guest",
        "owner_id": guest_id,
    })

    return {
        "authenticated": True,
        "role": "guest",
        "remaining_questions": remaining_questions(guest_id),
    }

@router.get("/auth/session")
def session_status(request: Request):

    try:
        require_session(request)
    except HTTPException:
        return {"authenticated": False}

    role = request.session["role"]

    return {
        "authenticated": True,
        "role": role,
        "remaining_questions": (
            remaining_questions(
                request.session["owner_id"]
            )
            if role == "guest"
            else None
        ),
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
    if not operation_lock.acquire(blocking=False):
        raise HTTPException(
            status_code=409,
            detail="A workspace operation is in progress. Please try again."
        )
    try:
        owner_id = current_owner(request)

        claim_conversation(
            conversation_id=str(conversation_id),
            owner_id=owner_id,
            already_exists=(
                get_conversation(str(conversation_id))
                is not None
            )
        )

        if request.session["role"] == "guest":
            consume_guest_question(owner_id)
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
    except HTTPException:
        raise
    
    except APIError as e:
        logger.warning(
            "Chat provider request failed: status=%s",
            e.code,
        )

        if e.code in TRANSIENT_STATUS_CODES:
            raise HTTPException(
                status_code=503,
                detail=(
                    "The AI service is temporarily unavailable. "
                    "Please try again shortly."
                ),
            ) from e

        if e.code == 429:
            raise HTTPException(
                status_code=503,
                detail=(
                    "The AI service has reached its usage limit. "
                    "Please try again later."
                ),
            ) from e

        raise HTTPException(
            status_code=502,
            detail="The AI provider could not process your request.",
        ) from e

    except Exception as e:
        logger.exception("Chat request failed")

        raise HTTPException(
            status_code=500,
            detail="Unable to process your request. Please try again."
        ) from e
    finally:
        operation_lock.release()




@router.post(
    "/ingest",
    dependencies=[Depends(require_owner)]
)
@limiter.limit("3/minute")
async def ingest(
    request: Request,
    file: UploadFile = File(...),
    x_admin_key: str = Header(default="")
):
    dest = None
    completed = False
    acquired = False

    try:
        verify_admin_key(x_admin_key)

        filename = Path(
            (file.filename or "").replace("\\", "/")
        ).name

        suffix = Path(filename).suffix.lower()

        if suffix not in SUPPORTED:
            raise HTTPException(
                status_code=400,
                detail="Unsupported document format."
            )

        if not operation_lock.acquire(blocking=False):
            raise HTTPException(
                status_code=409,
                detail="A workspace operation is in progress."
            )

        acquired = True

        upload_dir = Path(settings.upload_dir)
        upload_dir.mkdir(parents=True, exist_ok=True)

        dest = upload_dir / f"{uuid4().hex}_{filename}"

        total_size = 0

        with dest.open("xb") as output:
            while chunk := await file.read(64 * 1024):
                total_size += len(chunk)

                if total_size > settings.max_upload_bytes:
                    raise HTTPException(
                        status_code=413,
                        detail="Document exceeds the 10 MB limit."
                    )

                output.write(chunk)

        if total_size == 0:
            raise HTTPException(
                status_code=400,
                detail="Empty documents are not supported."
            )

        def process_document():
            docs = load_file(dest)
            chunks = chunk_documents(docs)

            if not chunks or not any(
                d.page_content.strip() for d in chunks
            ):
                raise ValueError("No readable document content")

            ids = add_documents(chunks)

            return len(chunks), len(ids)

        chunk_count, id_count = await run_in_threadpool(
            process_document
        )

        completed = True

        return {
            "message": "Document indexed",
            "file": filename,
            "chunks": chunk_count,
            "ids_created": id_count,
        }

    except HTTPException:
        raise

    except Exception:
        logger.exception("Document ingestion failed")

        raise HTTPException(
            status_code=500,
            detail="Unable to process the document."
        )

    finally:
        try:
            if dest is not None and not completed:
                dest.unlink(missing_ok=True)
        finally:
            if acquired:
                operation_lock.release()

            await file.close()



@router.get(
    "/conversations",
    dependencies=[Depends(require_session)]
)
def conversations(
    request: Request,
    limit: int = Query(default=50, ge=1, le=100)
):
    return {
        "conversations": list_conversations(
            limit=limit,
            owner_id=current_owner(request)
        )
    }

@router.get(
    "/conversations/{conversation_id}",
    dependencies=[Depends(require_session)]
)
def conversation_detail(request: Request, conversation_id: UUID):
    if not can_access(
        str(conversation_id),
        current_owner(request)
    ):
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )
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
def remove_conversation(request: Request, conversation_id: UUID):

    if not operation_lock.acquire(blocking=False):
        raise HTTPException(
            status_code=409,
            detail="A workspace operation is in progress."
        )

    try:
        if not can_access(
            str(conversation_id),
            current_owner(request)
        ):
            raise HTTPException(
                status_code=404,
                detail="Conversation not found"
            )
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

    finally:
        operation_lock.release()
