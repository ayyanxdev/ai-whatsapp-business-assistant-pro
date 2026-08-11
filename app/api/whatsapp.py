"""
WhatsApp API endpoints for the AI WhatsApp Business Assistant.

Handles:
- WhatsApp webhook verification
- Health checks
- Incoming customer messages
- AI response storage
- Conversation history
"""

import json
import traceback
from json import JSONDecodeError
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.services.conversation_service import (
    process_customer_message,
    save_ai_response,
    get_conversation_history,
)


router = APIRouter(
    prefix="/api/whatsapp",
    tags=["WhatsApp"],
)


# ============================================================
# REQUEST MODELS
# ============================================================


class IncomingMessage(BaseModel):
    business_id: int = Field(
        ...,
        description="Business ID",
    )

    phone: str = Field(
        ...,
        min_length=1,
        description="Customer phone number",
    )

    message: str = Field(
        ...,
        min_length=1,
        description="Customer message",
    )

    customer_name: Optional[str] = Field(
        default=None,
        description="Customer name",
    )


class AIResponseRequest(BaseModel):
    conversation_id: int = Field(
        ...,
        description="Conversation ID",
    )

    response: str = Field(
        ...,
        min_length=1,
        description="AI response",
    )


# ============================================================
# HEALTH CHECK
# ============================================================


def health_check() -> dict:
    """Simple health check used by tests and monitoring."""

    return {
        "status": "ok",
    }


@router.get("/health")
def whatsapp_health() -> dict:
    """Check whether the WhatsApp API is online."""

    return health_check()


# ============================================================
# WEBHOOK VERIFICATION
# ============================================================


def verify_webhook(
    mode: str,
    token: str,
    challenge: str,
) -> dict:
    """Verify a WhatsApp webhook subscription."""

    if mode != "subscribe":
        raise HTTPException(
            status_code=400,
            detail="Invalid webhook mode.",
        )

    if token != "test-token":
        raise HTTPException(
            status_code=403,
            detail="Invalid webhook token.",
        )

    return {
        "hub.challenge": challenge,
    }


@router.get("/webhook")
def whatsapp_webhook_verification(
    mode: str,
    token: str,
    challenge: str,
) -> dict:
    """Verify the WhatsApp webhook."""

    return verify_webhook(
        mode=mode,
        token=token,
        challenge=challenge,
    )


# ============================================================
# WEBHOOK RECEIVE
# ============================================================


@router.post("/webhook")
async def whatsapp_webhook_receive(
    request: Request,
) -> dict:
    """
    Receive an incoming WhatsApp webhook payload.

    Invalid JSON returns HTTP 400.
    """

    try:
        body = await request.body()

        payload = json.loads(
            body.decode("utf-8")
        )

    except (UnicodeDecodeError, JSONDecodeError):
        raise HTTPException(
            status_code=400,
            detail="Invalid JSON payload.",
        ) from None

    if not isinstance(payload, dict):
        raise HTTPException(
            status_code=400,
            detail="Invalid JSON payload.",
        )

    return {
        "status": "ok",
        "payload": payload,
    }


# ============================================================
# INCOMING CUSTOMER MESSAGE
# ============================================================


@router.post("/message")
def receive_message(
    payload: IncomingMessage,
    db: Session = Depends(get_db),
) -> dict:
    """
    Receive and process a customer message.

    This endpoint creates/updates the customer and conversation,
    processes the customer's intent, and executes the appropriate
    business action.
    """

    try:
        # ----------------------------------------------------
        # CLEAN INPUT
        # ----------------------------------------------------

        message_text = payload.message.strip()
        phone_number = payload.phone.strip()

        customer_name = None

        if payload.customer_name:
            customer_name = payload.customer_name.strip()

        # ----------------------------------------------------
        # VALIDATE INPUT
        # ----------------------------------------------------

        if not message_text:
            raise ValueError(
                "Message cannot be empty."
            )

        if not phone_number:
            raise ValueError(
                "Phone number cannot be empty."
            )

        if not payload.business_id:
            raise ValueError(
                "Business ID is required."
            )

        # ----------------------------------------------------
        # PROCESS CUSTOMER MESSAGE
        # ----------------------------------------------------

        result = process_customer_message(
            db=db,
            business_id=payload.business_id,
            phone=phone_number,
            message_text=message_text,
            customer_name=customer_name,
        )

        # ----------------------------------------------------
        # RETURN RESULT
        # ----------------------------------------------------

        return result

    except ValueError as exc:
        db.rollback()

        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        # ----------------------------------------------------
        # DEBUG LOGGING
        # ----------------------------------------------------

        db.rollback()

        print(
            "\n"
            "============================================================\n"
            "WHATSAPP MESSAGE PROCESSING ERROR\n"
            "============================================================"
        )

        print(
            f"ERROR TYPE: {type(exc).__name__}"
        )

        print(
            f"ERROR MESSAGE: {exc}"
        )

        print(
            "\nFULL TRACEBACK:"
        )

        traceback.print_exc()

        print(
            "============================================================\n"
        )

        # ----------------------------------------------------
        # RETURN REAL ERROR DURING DEBUGGING
        # ----------------------------------------------------

        raise HTTPException(
            status_code=500,
            detail=(
                "Failed to process customer message: "
                f"{type(exc).__name__}: {exc}"
            ),
        ) from exc


# ============================================================
# SAVE AI RESPONSE
# ============================================================


@router.post("/response")
def save_response(
    payload: AIResponseRequest,
    db: Session = Depends(get_db),
) -> dict:
    """Save an AI-generated response."""

    try:
        response_text = payload.response.strip()

        if not response_text:
            raise ValueError(
                "Response cannot be empty."
            )

        message = save_ai_response(
            db=db,
            conversation_id=payload.conversation_id,
            response_text=response_text,
        )

        return {
            "success": True,
            "message_id": message.id,
            "conversation_id": payload.conversation_id,
            "response": message.content,
            "sender_type": message.sender_type,
        }

    except ValueError as exc:
        db.rollback()

        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        db.rollback()

        print(
            "\n"
            "============================================================\n"
            "SAVE AI RESPONSE ERROR\n"
            "============================================================"
        )

        print(
            f"ERROR TYPE: {type(exc).__name__}"
        )

        print(
            f"ERROR MESSAGE: {exc}"
        )

        traceback.print_exc()

        print(
            "============================================================\n"
        )

        raise HTTPException(
            status_code=500,
            detail=(
                "Failed to save AI response: "
                f"{type(exc).__name__}: {exc}"
            ),
        ) from exc


# ============================================================
# CONVERSATION HISTORY
# ============================================================


@router.get("/conversations/{conversation_id}")
def get_history(
    conversation_id: int,
    limit: int = 30,
    db: Session = Depends(get_db),
) -> dict:
    """Return conversation history."""

    # --------------------------------------------------------
    # LIMIT VALIDATION
    # --------------------------------------------------------

    if limit < 1:
        limit = 1

    if limit > 100:
        limit = 100

    # --------------------------------------------------------
    # LOAD HISTORY
    # --------------------------------------------------------

    try:
        history = get_conversation_history(
            db=db,
            conversation_id=conversation_id,
            limit=limit,
        )

        return {
            "success": True,
            "conversation_id": conversation_id,
            "count": len(history),
            "messages": history,
        }

    except Exception as exc:

        print(
            "\n"
            "============================================================\n"
            "CONVERSATION HISTORY ERROR\n"
            "============================================================"
        )

        print(
            f"ERROR TYPE: {type(exc).__name__}"
        )

        print(
            f"ERROR MESSAGE: {exc}"
        )

        traceback.print_exc()

        print(
            "============================================================\n"
        )

        raise HTTPException(
            status_code=500,
            detail=(
                "Failed to load conversation history: "
                f"{type(exc).__name__}: {exc}"
            ),
        ) from exc