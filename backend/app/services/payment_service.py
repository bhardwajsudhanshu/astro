"""Payment gateway integration service for Razorpay orders and RevenueCat webhooks."""

from __future__ import annotations

import hashlib
import hmac
import uuid
from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Final

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models import PaymentGateway, Transaction, TransactionStatus
from app.services.credit_service import add_credits_atomic


@dataclass(frozen=True)
class CreditPack:
    """Catalog definition for purchasable credit bundles."""

    pack_id: str
    credits: int
    price_inr: Decimal
    price_usd: Decimal


CREDIT_PACKS: Final[dict[str, CreditPack]] = {
    "starter_15": CreditPack(
        pack_id="starter_15",
        credits=15,
        price_inr=Decimal("199.00"),
        price_usd=Decimal("2.99"),
    ),
    "seeker_50": CreditPack(
        pack_id="seeker_50",
        credits=50,
        price_inr=Decimal("499.00"),
        price_usd=Decimal("6.99"),
    ),
    "master_150": CreditPack(
        pack_id="master_150",
        credits=150,
        price_inr=Decimal("1199.00"),
        price_usd=Decimal("14.99"),
    ),
}

REVENUECAT_PRODUCT_CREDITS: Final[dict[str, int]] = {
    "astroai_credits_15": 15,
    "astroai_credits_50": 50,
    "astroai_credits_150": 150,
}


class PaymentVerificationError(Exception):
    """Raised when a payment gateway signature or API call fails."""


class PaymentService:
    """Handles Razorpay order creation/verification and RevenueCat mobile IAP webhooks."""

    async def create_razorpay_order(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        pack_id: str,
        currency: str = "INR",
    ) -> Transaction:
        """Create a Razorpay order via REST API and persist a pending Transaction."""
        pack = CREDIT_PACKS.get(pack_id)
        if pack is None:
            raise PaymentVerificationError(f"Unknown credit pack: {pack_id}")

        amount = pack.price_inr if currency == "INR" else pack.price_usd
        amount_subunits = int(amount * 100)
        settings = get_settings()

        if not settings.RAZORPAY_KEY_ID or not settings.RAZORPAY_KEY_SECRET:
            raise PaymentVerificationError(
                "Razorpay credentials are not configured on the server."
            )

        receipt = f"astro_{uuid.uuid4().hex[:20]}"
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.post(
                "https://api.razorpay.com/v1/orders",
                auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET),
                json={
                    "amount": amount_subunits,
                    "currency": currency,
                    "receipt": receipt,
                    "notes": {
                        "user_id": str(user_id),
                        "pack_id": pack_id,
                        "credits": str(pack.credits),
                    },
                },
            )

        if response.status_code >= 400:
            raise PaymentVerificationError(
                f"Razorpay order creation failed ({response.status_code}): {response.text}"
            )

        order_data = response.json()
        order_id = order_data["id"]

        tx = Transaction(
            user_id=user_id,
            gateway=PaymentGateway.RAZORPAY,
            amount=amount,
            currency=currency,
            credits_added=pack.credits,
            status=TransactionStatus.PENDING,
            gateway_order_id=order_id,
            metadata_json={"pack_id": pack_id, "receipt": receipt},
        )
        db.add(tx)
        await db.commit()
        await db.refresh(tx)
        return tx

    async def verify_and_fulfill_razorpay(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        razorpay_order_id: str,
        razorpay_payment_id: str,
        razorpay_signature: str,
    ) -> tuple[Transaction, int]:
        """Verify HMAC-SHA256 Razorpay signature and atomically credit user wallet."""
        settings = get_settings()
        if not settings.RAZORPAY_KEY_SECRET:
            raise PaymentVerificationError("Razorpay secret is not configured.")

        message = f"{razorpay_order_id}|{razorpay_payment_id}".encode("utf-8")
        expected_sig = hmac.new(
            settings.RAZORPAY_KEY_SECRET.encode("utf-8"),
            message,
            hashlib.sha256,
        ).hexdigest()

        if not hmac.compare_digest(expected_sig, razorpay_signature):
            raise PaymentVerificationError("Invalid Razorpay payment signature.")

        stmt = (
            select(Transaction)
            .where(
                Transaction.gateway_order_id == razorpay_order_id,
                Transaction.user_id == user_id,
            )
            .with_for_update()
        )
        result = await db.execute(stmt)
        tx = result.scalar_one_or_none()
        if tx is None:
            raise PaymentVerificationError("Transaction order not found for user.")

        if tx.status == TransactionStatus.COMPLETED:
            # Idempotent return if already fulfilled
            from app.models import User

            u_res = await db.execute(select(User.wallet_credits).where(User.id == user_id))
            balance = int(u_res.scalar_one())
            return tx, balance

        tx.status = TransactionStatus.COMPLETED
        tx.gateway_payment_id = razorpay_payment_id
        new_balance = await add_credits_atomic(
            db=db,
            user_id=user_id,
            amount=tx.credits_added,
        )
        await db.commit()
        await db.refresh(tx)
        return tx, new_balance

    async def handle_revenuecat_webhook(
        self,
        db: AsyncSession,
        authorization_header: str | None,
        payload: dict[str, Any],
    ) -> Transaction | None:
        """Process RevenueCat purchase events idempotently to top up mobile IAP credits."""
        settings = get_settings()
        expected_auth = settings.REVENUECAT_WEBHOOK_AUTH_TOKEN
        if expected_auth:
            provided = (authorization_header or "").removeprefix("Bearer ").strip()
            if not hmac.compare_digest(provided, expected_auth):
                raise PaymentVerificationError("Unauthorized RevenueCat webhook.")

        event = payload.get("event", {})
        event_type = event.get("type", "")
        if event_type not in {"INITIAL_PURCHASE", "NON_RENEWING_PURCHASE", "RENEWAL"}:
            return None

        app_user_id = event.get("app_user_id")
        product_id = event.get("product_id", "")
        tx_id = event.get("transaction_id") or event.get("id")
        if not app_user_id or not tx_id:
            raise PaymentVerificationError("Missing app_user_id or transaction_id.")

        credits = REVENUECAT_PRODUCT_CREDITS.get(product_id)
        if credits is None:
            raise PaymentVerificationError(f"Unmapped RevenueCat product: {product_id}")

        user_uuid = uuid.UUID(str(app_user_id))
        existing = await db.execute(
            select(Transaction).where(Transaction.gateway_order_id == str(tx_id))
        )
        existing_tx = existing.scalar_one_or_none()
        if existing_tx is not None:
            return existing_tx

        price = Decimal(str(event.get("price_in_purchased_currency") or "0.00"))
        currency = str(event.get("currency") or "USD")

        tx = Transaction(
            user_id=user_uuid,
            gateway=PaymentGateway.REVENUECAT,
            amount=price,
            currency=currency[:10],
            credits_added=credits,
            status=TransactionStatus.COMPLETED,
            gateway_order_id=str(tx_id),
            gateway_payment_id=str(event.get("original_transaction_id") or tx_id),
            metadata_json={"product_id": product_id, "event_type": event_type},
        )
        db.add(tx)
        await add_credits_atomic(db=db, user_id=user_uuid, amount=credits)
        await db.commit()
        await db.refresh(tx)
        return tx
