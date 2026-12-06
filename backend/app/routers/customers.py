from backend.app.security import verify_password
from backend.app.auth import create_access_token
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app import models, schemas
from backend.app.security import hash_password

router = APIRouter()


@router.post(
    "/register",
    response_model=schemas.CustomerResponse,
    status_code=status.HTTP_201_CREATED
)
def register_customer(
    customer: schemas.CustomerCreate,
    db: Session = Depends(get_db)
):
    # Check if email already exists
    existing_customer = db.query(models.Customer).filter(
        models.Customer.email == customer.email
    ).first()

    if existing_customer:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

    # Hash customer password
    hashed_password = hash_password(customer.password)

    # Create customer
    new_customer = models.Customer(
        full_name=customer.full_name,
        email=customer.email,
        hashed_password=hashed_password
    )

    db.add(new_customer)
    db.commit()
    db.refresh(new_customer)

    return new_customer

@router.post("/login")
def login_customer(
    customer: schemas.CustomerLogin,
    db: Session = Depends(get_db)
):
    # Find customer by email
    existing_customer = db.query(models.Customer).filter(
        models.Customer.email == customer.email
    ).first()

    if not existing_customer:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    # Verify password
    if not verify_password(
        customer.password,
        existing_customer.hashed_password
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    if not existing_customer.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is inactive"
        )

    # Generate JWT token
    access_token = create_access_token(
        {"sub": str(existing_customer.id), "role": "customer"}
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "customer_id": existing_customer.id,
        "full_name": existing_customer.full_name
    }
