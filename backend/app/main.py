
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.app.database import engine, Base
from backend.app import models
from backend.app.routers import plans, customers, subscriptions, webhooks
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="SaaS Subscription Management System",
    description="Manage customers, subscription plans, and payments.",
    version="1.0.0"
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)
# Register routers
app.include_router(
    plans.router,
    prefix="/plans",
    tags=["Subscription Plans"]
)
app.include_router(
    subscriptions.router,
    prefix="/subscriptions",
    tags=["Subscriptions"]
)
app.include_router(
    webhooks.router,
    prefix="/webhooks",
    tags=["Paystack Webhooks"]
)
app.include_router(
    customers.router,
    prefix="/customers",
    tags=["Customers"]
)


@app.get("/")
def home():
    return {
        "message": "Welcome to the SaaS Subscription Management System",
        "status": "Running successfully"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "database": "connected"
    }
