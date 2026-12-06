
import os
import secrets
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP

import requests
from dotenv import load_dotenv
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app import models
from backend.app.dependencies import get_current_customer

load_dotenv()

router = APIRouter()

PAYSTACK_URL = "https://api.paystack.co"


def get_paystack_headers():
    secret_key = os.getenv("PAYSTACK_SECRET_KEY")

    if not secret_key:
        raise HTTPException(
            status_code=500,
            detail="Paystack secret key is not configured"
        )

    return {
        "Authorization": f"Bearer {secret_key}",
        "Content-Type": "application/json"
    }



# Create a subscription without Paystack
@router.post("/", status_code=status.HTTP_201_CREATED)
def create_subscription(
    plan_id: int,
    db: Session = Depends(get_db),
    customer: models.Customer = Depends(get_current_customer)
):
    plan = db.query(models.SubscriptionPlan).filter(
        models.SubscriptionPlan.id == plan_id,
        models.SubscriptionPlan.is_active == True
    ).first()

    if not plan:
        raise HTTPException(
            status_code=404,
            detail="Subscription plan not found or inactive"
        )

    existing = db.query(models.Subscription).filter(
        models.Subscription.customer_id == customer.id,
        models.Subscription.status.in_(["active", "pending"])
    ).first()

    if existing:
        raise HTTPException(
            status_code=400,
            detail="You already have an active or pending subscription"
        )

    # Activate subscription immediately without online payment
    now = datetime.now(timezone.utc)

    subscription = models.Subscription(
        customer_id=customer.id,
        plan_id=plan.id,
        status="active",
        start_date=now,
        end_date=now + timedelta(days=plan.duration_days)
    )

    db.add(subscription)
    db.commit()
    db.refresh(subscription)

    return {
        "message": "Subscription activated successfully",
        "subscription_id": subscription.id,
        "customer_id": customer.id,
        "plan_id": plan.id,
        "plan_name": plan.name,
        "status": subscription.status,
        "start_date": subscription.start_date,
        "end_date": subscription.end_date
    }


# Verify Paystack payment
@router.post("/{subscription_id}/verify")
def verify_payment(
    subscription_id: int,
    db: Session = Depends(get_db),
    customer: models.Customer = Depends(get_current_customer)
):
    subscription = db.query(models.Subscription).filter(
        models.Subscription.id == subscription_id,
        models.Subscription.customer_id == customer.id
    ).first()

    if not subscription:
        raise HTTPException(status_code=404, detail="Subscription not found")

    if subscription.status == "active":
        return {
            "message": "Subscription is already active",
            "subscription_id": subscription.id,
            "status": subscription.status
        }

    if subscription.status != "pending" or not subscription.paystack_reference:
        raise HTTPException(
            status_code=400,
            detail="No pending Paystack payment found for this subscription"
        )

    plan = db.query(models.SubscriptionPlan).filter(
        models.SubscriptionPlan.id == subscription.plan_id
    ).first()

    if not plan:
        raise HTTPException(status_code=404, detail="Subscription plan not found")

    expected_amount = int(
        (Decimal(str(plan.price)) * 100).quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )
    )

    try:
        response = requests.get(
            f"{PAYSTACK_URL}/transaction/verify/{subscription.paystack_reference}",
            headers=get_paystack_headers(),
            timeout=30
        )
        result = response.json()

    except requests.RequestException:
        raise HTTPException(
            status_code=502,
            detail="Could not connect to Paystack"
        )

    except ValueError:
        raise HTTPException(
            status_code=502,
            detail="Invalid response received from Paystack"
        )

    if not response.ok or not result.get("status"):
        raise HTTPException(
            status_code=400,
            detail=result.get("message", "Payment verification failed")
        )

    payment = result["data"]

    if payment.get("reference") != subscription.paystack_reference:
        raise HTTPException(status_code=400, detail="Payment reference mismatch")

    if payment.get("status") != "success":
        return {
            "message": "Payment has not been completed successfully",
            "subscription_id": subscription.id,
            "payment_status": payment.get("status"),
            "subscription_status": subscription.status
        }

    if payment.get("amount") != expected_amount:
        raise HTTPException(status_code=400, detail="Payment amount mismatch")

    if payment.get("currency") != "NGN":
        raise HTTPException(status_code=400, detail="Payment currency mismatch")

    now = datetime.now(timezone.utc)

    subscription.status = "active"
    subscription.start_date = now
    subscription.end_date = now + timedelta(days=plan.duration_days)

    db.commit()
    db.refresh(subscription)

    return {
        "message": "Payment verified successfully. Subscription activated.",
        "subscription_id": subscription.id,
        "status": subscription.status,
        "start_date": subscription.start_date,
        "end_date": subscription.end_date
    }


# Get logged-in customer's subscriptions
@router.get("/")
def get_my_subscriptions(
    db: Session = Depends(get_db),
    customer: models.Customer = Depends(get_current_customer)
):
    return db.query(models.Subscription).filter(
        models.Subscription.customer_id == customer.id
    ).all()


# Get one subscription
@router.get("/{subscription_id}")
def get_subscription(
    subscription_id: int,
    db: Session = Depends(get_db),
    customer: models.Customer = Depends(get_current_customer)
):
    subscription = db.query(models.Subscription).filter(
        models.Subscription.id == subscription_id,
        models.Subscription.customer_id == customer.id
    ).first()

    if not subscription:
        raise HTTPException(status_code=404, detail="Subscription not found")

    return subscription


# Cancel a subscription
@router.patch("/{subscription_id}/cancel")
def cancel_subscription(
    subscription_id: int,
    db: Session = Depends(get_db),
    customer: models.Customer = Depends(get_current_customer)
):
    subscription = db.query(models.Subscription).filter(
        models.Subscription.id == subscription_id,
        models.Subscription.customer_id == customer.id
    ).first()

    if not subscription:
        raise HTTPException(status_code=404, detail="Subscription not found")

    if subscription.status not in ["active", "pending"]:
        raise HTTPException(
            status_code=400,
            detail="Subscription cannot be cancelled"
        )

    subscription.status = "cancelled"
    db.commit()
    db.refresh(subscription)

    return {
        "message": "Subscription cancelled successfully",
        "subscription_id": subscription.id,
        "status": subscription.status
    }
