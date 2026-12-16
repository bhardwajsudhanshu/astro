"""Payment endpoints for Razorpay checkout and RevenueCat mobile IAP webhooks."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.database import get_db_session
from app.models import PaymentGateway, Transaction, User
from app.schemas import (
    RazorpayVerifyRequest,
    RevenueCatWebhookPayload,
    TransactionCreateOrderRequest,
    TransactionOrderResponse,
    TransactionRead,
)
from app.services.payment_service import (
    CREDIT_PACKS,
    PaymentService,
    PaymentVerificationError,
)

router = APIRouter(prefix="/payments", tags=["Payments & Credits"])


@router.get("/packs")
async def list_credit_packs() -> list[dict[str, Any]]:
    """Return available credit bundles for Flutter & Next.js paywall modals."""
    return [
        {
            "pack_id": pack.pack_id,
            "credits": pack.credits,
            "price_inr": str(pack.price_inr),
            "price_usd": str(pack.price_usd),
        }
        for pack in CREDIT_PACKS.values()
    ]


@router.post("/razorpay/order", response_model=TransactionOrderResponse)
async def create_razorpay_order(
    payload: TransactionCreateOrderRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> TransactionOrderResponse:
    """Create a Razorpay order for purchasing wallet credits."""
    service = PaymentService()
    settings = get_settings()
    try:
        tx = await service.create_razorpay_order(
            db=db,
            user_id=current_user.id,
            pack_id=payload.pack_id,
            currency=payload.currency,
        )
    except PaymentVerificationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    return TransactionOrderResponse(
        transaction_id=tx.id,
        gateway=PaymentGateway.RAZORPAY,
        gateway_order_id=tx.gateway_order_id,
        amount=tx.amount,
        currency=tx.currency,
        credits_added=tx.credits_added,
        razorpay_key_id=settings.RAZORPAY_KEY_ID,
    )


@router.post("/razorpay/verify")
async def verify_razorpay_payment(
    payload: RazorpayVerifyRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> dict[str, Any]:
    """Verify Razorpay payment signature and credit user wallet atomically."""
    service = PaymentService()
    try:
        tx, new_balance = await service.verify_and_fulfill_razorpay(
            db=db,
            user_id=current_user.id,
            razorpay_order_id=payload.razorpay_order_id,
            razorpay_payment_id=payload.razorpay_payment_id,
            razorpay_signature=payload.razorpay_signature,
        )
    except PaymentVerificationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    return {
        "status": "verified",
        "transaction": TransactionRead.model_validate(tx),
        "wallet_credits": new_balance,
    }


@router.post("/webhooks/revenuecat", status_code=status.HTTP_200_OK)
async def revenuecat_webhook(
    payload: RevenueCatWebhookPayload,
    db: Annotated[AsyncSession, Depends(get_db_session)],
    authorization: Annotated[str | None, Header()] = None,
) -> dict[str, Any]:
    """Idempotent RevenueCat webhook handler for iOS/Android credit purchases."""
    service = PaymentService()
    try:
        tx = await service.handle_revenuecat_webhook(
            db=db,
            authorization_header=authorization,
            payload=payload.model_dump(),
        )
    except PaymentVerificationError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc

    return {
        "processed": tx is not None,
        "transaction_id": str(tx.id) if tx else None,
    }


@router.get("/transactions", response_model=list[TransactionRead])
async def list_user_transactions(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[TransactionRead]:
    """List credit purchase transactions for the authenticated user."""
    result = await db.execute(
        select(Transaction)
        .where(Transaction.user_id == current_user.id)
        .order_by(Transaction.created_at.desc())
    )
    return [TransactionRead.model_validate(t) for t in result.scalars().all()]
