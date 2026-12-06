
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app import models, schemas

router = APIRouter()


# Create a subscription plan
@router.post("/", response_model=schemas.SubscriptionPlanResponse)
def create_plan(
    plan: schemas.SubscriptionPlanCreate,
    db: Session = Depends(get_db)
):
    new_plan = models.SubscriptionPlan(**plan.model_dump())

    db.add(new_plan)
    db.commit()
    db.refresh(new_plan)

    return new_plan


# Get all subscription plans
@router.get("/", response_model=list[schemas.SubscriptionPlanResponse])
def get_plans(db: Session = Depends(get_db)):
    return db.query(models.SubscriptionPlan).all()


# Get a single subscription plan
@router.get("/{plan_id}", response_model=schemas.SubscriptionPlanResponse)
def get_plan(plan_id: int, db: Session = Depends(get_db)):
    plan = db.query(models.SubscriptionPlan).filter(
        models.SubscriptionPlan.id == plan_id
    ).first()

    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")

    return plan

# Update a subscription plan
@router.put("/{plan_id}")
def update_plan(
    plan_id: int,
    plan: schemas.SubscriptionPlanCreate,
    db: Session = Depends(get_db)
):
    existing_plan = db.query(models.SubscriptionPlan).filter(
        models.SubscriptionPlan.id == plan_id
    ).first()

    if not existing_plan:
        raise HTTPException(status_code=404, detail="Plan not found")

    for key, value in plan.model_dump().items():
        setattr(existing_plan, key, value)

    db.commit()
    db.refresh(existing_plan)

    return existing_plan


# Delete a subscription plan
@router.delete("/{plan_id}")
def delete_plan(
    plan_id: int,
    db: Session = Depends(get_db)
):
    existing_plan = db.query(models.SubscriptionPlan).filter(
        models.SubscriptionPlan.id == plan_id
    ).first()

    if not existing_plan:
        raise HTTPException(status_code=404, detail="Plan not found")

    db.delete(existing_plan)
    db.commit()

    return {"message": "Subscription plan deleted successfully"}
