
from pydantic import BaseModel, ConfigDict, EmailStr
from typing import Optional


# SUBSCRIPTION PLAN SCHEMAS

class SubscriptionPlanCreate(BaseModel):
    name: str
    description: Optional[str] = None
    price: float
    billing_cycle: str
    duration_days: int


class SubscriptionPlanUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None
    billing_cycle: Optional[str] = None
    duration_days: Optional[int] = None
    is_active: Optional[bool] = None


class SubscriptionPlanResponse(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    price: float
    billing_cycle: str
    duration_days: int
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


# CUSTOMER SCHEMAS

class CustomerCreate(BaseModel):
    full_name: str
    email: EmailStr
    password: str


class CustomerResponse(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class CustomerLogin(BaseModel):
    email: EmailStr
    password: str
