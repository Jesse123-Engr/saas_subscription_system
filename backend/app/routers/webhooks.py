
import os
import json
import hmac
import hashlib
import time

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Request, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app import models

router = APIRouter()


def verify_paystack_signature(request_body: bytes, request: Request):
    # Support the newer Paystack signing secret
    webhook_secret = os.getenv("PAYSTACK_WEBHOOK_SECRET")
    signature_header = request.headers.get("paystack-signature")

    if webhook_secret and signature_header:
        timestamp = None
        signatures = []

        for part in signature_header.split(","):
            key, separator, value = part.strip().partition("=")

            if not separator:
                continue

            if key == "t":
                timestamp = value

            elif key == "v1":
                _, separator, signature = value.partition(":")
                if separator:
                    signatures.append(signature)

        if not timestamp or not timestamp.isdigit():
            return False

        if abs(int(time.time()) - int(timestamp)) > 300:
            return False

        signed_payload = timestamp.encode() + b"." + request_body

        expected = hmac.new(
            webhook_secret.encode(),
            signed_payload,
            hashlib.sha512
        ).hexdigest()

        if any(
            hmac.compare_digest(expected, signature)
            for signature in signatures
        ):
            return True

    # Support the older signature using the Paystack secret key
    secret_key = os.getenv("PAYSTACK_SECRET_KEY")
    old_signature = request.headers.get("x-paystack-signature")

    if secret_key and old_signature:
        expected = hmac.new(
            secret_key.encode(),
            request_body,
            hashlib.sha512
        ).hexdigest()

        if hmac.compare_digest(expected, old_signature):
            return True

    return False


@router.post("/paystack")
async def paystack_webhook(
    request: Request,
    db: Session = Depends(get_db)
):
    raw_body = await request.body()

    if not verify_paystack_signature(raw_body, request):
        raise HTTPException(
            status_code=401,
            detail="Invalid Paystack webhook signature"
        )

    try:
        event = json.loads(raw_body)
    except json.JSONDecodeError:
        raise HTTPException(
            status_code=400,
            detail="Invalid webhook payload"
        )

    # We only process successful payments
    if event.get("event") != "charge.success":
        return {"message": "Webhook received"}

    payment = event.get("data", {})

    reference = payment.get("reference")

    if payment.get("status") != "success" or not reference:
        return {"message": "Payment event ignored"}

    subscription = db.query(models.Subscription).filter(
        models.Subscription.paystack_reference == reference
    ).first()

    if not subscription:
        return {"message": "Subscription not found"}

    # Prevent duplicate processing
    if subscription.status == "active":
        return {"message": "Subscription already activated"}

    if subscription.status != "pending":
        return {"message": "Subscription is not pending"}

    plan = db.query(models.SubscriptionPlan).filter(
        models.SubscriptionPlan.id == subscription.plan_id
    ).first()

    if not plan:
        return {"message": "Subscription plan not found"}

    expected_amount = round(plan.price * 100)

    if payment.get("amount") != expected_amount:
        raise HTTPException(
            status_code=400,
            detail="Payment amount mismatch"
        )

    if payment.get("currency") != "NGN":
        raise HTTPException(
            status_code=400,
            detail="Payment currency mismatch"
        )

    now = datetime.now(timezone.utc)

    subscription.status = "active"
    subscription.start_date = now
    subscription.end_date = now + timedelta(
        days=plan.duration_days
    )

    db.commit()

    return {
        "message": "Webhook processed successfully",
        "subscription_id": subscription.id,
        "status": subscription.status
    }
