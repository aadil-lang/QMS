from uuid import uuid4

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token
from app.models.customer import Customer
from app.models.product import Product
from app.models.user import User, UserRole

pytestmark = pytest.mark.asyncio

async def create_test_user(db: AsyncSession, role: UserRole = UserRole.QUALITY_MANAGER) -> User:
    user = User(
        email=f"test_{uuid4()}@example.com",
        full_name="Test User",
        hashed_password="hashed_password",
        role=role.value
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user

async def create_test_customer(db: AsyncSession) -> Customer:
    customer = Customer(name="Test Customer")
    db.add(customer)
    await db.commit()
    await db.refresh(customer)
    return customer

async def create_test_product(db: AsyncSession) -> Product:
    product = Product(name="Test Product")
    db.add(product)
    await db.commit()
    await db.refresh(product)
    return product

async def get_auth_headers(user: User) -> dict:
    token = create_access_token(str(user.id), user.role)
    return {"Authorization": f"Bearer {token}"}

async def test_create_complaint(client: AsyncClient, db: AsyncSession):
    user = await create_test_user(db)
    customer = await create_test_customer(db)
    product = await create_test_product(db)
    
    headers = await get_auth_headers(user)
    
    payload = {
        "customer_id": str(customer.id),
        "customer_name": customer.name,
        "product_id": str(product.id),
        "batch_number": "BATCH-001",
        "manufacturing_date": "2023-01-01",
        "expiry_date": "2025-01-01",
        "complaint_type": "Quality",
        "description": "This is a detailed description of the complaint.",
        "severity": "HIGH",
        "source": "EMAIL"
    }
    
    response = await client.post("/api/v1/complaints", json=payload, headers=headers)
    assert response.status_code == 201
    data = response.json()
    assert data["complaint_number"].startswith("CC-")
    assert data["status"] == "UPLOADED"
    assert data["batch_number"] == "BATCH-001"

async def test_create_complaint_invalid_dates(client: AsyncClient, db: AsyncSession):
    user = await create_test_user(db)
    customer = await create_test_customer(db)
    product = await create_test_product(db)
    
    headers = await get_auth_headers(user)
    
    payload = {
        "customer_id": str(customer.id),
        "customer_name": customer.name,
        "product_id": str(product.id),
        "batch_number": "BATCH-001",
        "manufacturing_date": "2025-01-01",
        "expiry_date": "2023-01-01", # Invalid: Before mfg date
        "complaint_type": "Quality",
        "description": "This is a detailed description of the complaint.",
        "severity": "HIGH",
        "source": "EMAIL"
    }
    
    response = await client.post("/api/v1/complaints", json=payload, headers=headers)
    assert response.status_code == 422 # Validation Error

async def test_list_complaints(client: AsyncClient, db: AsyncSession):
    user = await create_test_user(db)
    headers = await get_auth_headers(user)
    
    response = await client.get("/api/v1/complaints", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data
