from decimal import Decimal
import pytest
import uuid
from uuid import UUID
import random
import string
from src.ebcom.core.token import verify_token


@pytest.mark.asyncio
async def test_full_integration(async_client):
    import os

    assert os.getenv("APP_ENV") == "test", "Running in test environment!"
    assert "sqlite" in os.getenv("DATABASE_URL"), "Using test database!"

    print(f"Using database: {os.getenv('DATABASE_URL')}")


def generate_random_username(prefix="user"):
    random_suffix = "".join(random.choices(string.ascii_lowercase + string.digits, k=6))
    return f"{prefix}_{random_suffix}"


def generate_random_phone(prefix="phone"):
    random_suffix = "".join(random.choices(string.ascii_lowercase + string.digits, k=6))
    return f"{prefix}_{random_suffix}"


@pytest.mark.asyncio
async def test_full_integration(async_client):
    client = async_client

    print("=== Starting Full Integration Test ===")

    # تولید نام کاربری یکتا
    admin_username = generate_random_username("admin")
    user_1_username = generate_random_username("user")
    user_2_username = generate_random_username("user")

    admin_phone = generate_random_phone("admin")
    user_1_phone = generate_random_phone("user")
    user_2_phone = generate_random_phone("user")

    # -------- Admin registration --------
    admin_payload = {
        "user_name": admin_username,
        "password": "admin123",
        "email": f"{admin_username}@test.com",
        "phone": f"{admin_phone}",
    }
    r = await client.post("/v1/auth/admin/register", json=admin_payload)
    print(f"Admin register: {r.status_code} - {r.text}")
    assert r.status_code in (200, 201), f"Admin register failed: {r.text}"
    admin_data = r.json()
    admin_id = admin_data["user_id"]

    # -------- Admin login --------
    r = await client.post(
        "/v1/auth/login", json={"user_name": admin_username, "password": "admin123"}
    )
    print(f"Admin login: {r.status_code} - {r.text}")
    assert r.status_code == 200, f"Admin login failed: {r.text}"
    admin_token = r.json()["access"]

    # بررسی توکن ادمین
    admin_payload = verify_token(admin_token)
    print(f"Admin token payload: {admin_payload}")
    assert admin_payload is not None, "Admin token is invalid"

    # -------- User registration --------
    user_1_payload = {
        "user_name": user_1_username,
        "password": "pass123",
        "email": f"{user_1_username}@test.com",
        "phone": f"{user_1_phone}",
    }
    user_2_payload = {
        "user_name": user_2_username,
        "password": "pass123",
        "email": f"{user_2_username}@test.com",
        "phone": f"{user_2_phone}",
    }
    # user 1 register
    r = await client.post("/v1/auth/register", json=user_1_payload)
    print(f"User register: {r.status_code} - {r.text}")
    assert r.status_code in (200, 201), f"User register failed: {r.text}"
    user_1_data = r.json()
    user_1_id = user_1_data["user_id"]

    # user 2 register
    r = await client.post("/v1/auth/register", json=user_2_payload)
    print(f"User register: {r.status_code} - {r.text}")
    assert r.status_code in (200, 201), f"User register failed: {r.text}"
    user_2_data = r.json()
    user_2_id = user_2_data["user_id"]

    # -------- User login --------
    # user 1
    r = await client.post(
        "/v1/auth/login", json={"user_name": user_1_username, "password": "pass123"}
    )
    print(f"User login: {r.status_code} - {r.text}")
    assert r.status_code == 200, f"User login failed: {r.text}"
    user_1_token = r.json()["access"]
    # user 2
    user_1_payload = verify_token(user_1_token)
    print(f"User token payload: {user_1_payload}")
    assert user_1_payload is not None, "User token is invalid"

    # user 2
    r = await client.post(
        "/v1/auth/login", json={"user_name": user_2_username, "password": "pass123"}
    )
    print(f"User login: {r.status_code} - {r.text}")
    assert r.status_code == 200, f"User login failed: {r.text}"
    user_2_token = r.json()["access"]

    user_2_payload = verify_token(user_2_token)
    print(f"User token payload: {user_2_payload}")
    assert user_2_payload is not None, "User token is invalid"

    headers_user_1 = {"Authorization": f"Bearer {user_1_token}"}
    headers_admin = {"Authorization": f"Bearer {admin_token}"}

    r = await client.get("/v1/accounts/balance", headers=headers_user_1)
    print(f"Initial balance check: {r.status_code} - {r.text}")
    assert r.status_code != 401, f"Token validation failed: {r.text}"

    # -------- User deposit --------
    idempotency = str(uuid.uuid4())
    print(f"Attempting deposit with idempotency key: {idempotency}")

    r = await client.post(
        "/v1/accounts/deposit",
        json={"amount": 100},
        headers={**headers_user_1, "idempotency-Key": idempotency},
    )
    print(f"Deposit response: {r.status_code} - {r.text}")
    assert r.status_code == 200, f"Deposit failed: {r.status_code}, {r.text}"

    deposit_data = r.json()
    assert "id" in deposit_data

    # -------- User withdraw --------
    idempotency = str(uuid.uuid4())
    r = await client.post(
        "/v1/accounts/withdraw",
        json={"amount": 50},
        headers={**headers_user_1, "idempotency-Key": idempotency},
    )
    print(f"Withdraw response: {r.status_code} - {r.text}")
    assert r.status_code == 200, f"Withdraw failed: {r.status_code}, {r.text}"
    withdraw_data = r.json()
    assert "id" in withdraw_data

    # -------- User reserve --------
    idempotency = str(uuid.uuid4())
    r = await client.post(
        "/v1/accounts/reserve",
        json={"amount": 20},
        headers={**headers_user_1, "idempotency-Key": idempotency},
    )
    print(f"Reserve response: {r.status_code} - {r.text}")
    assert r.status_code == 200, f"Reserve failed: {r.status_code}, {r.text}"
    reserve_data = r.json()
    assert "reservation_id" in reserve_data

    # -------- User release --------
    idempotency = str(uuid.uuid4())
    r = await client.post(
        "/v1/accounts/release",
        json={"amount": 20},
        headers={**headers_user_1, "idempotency-Key": idempotency},
    )
    print(f"Release response: {r.status_code} - {r.text}")
    assert r.status_code == 200, f"Release failed: {r.status_code}, {r.text}"
    release_data = r.json()
    assert "released_amount" in release_data

    # -------- Transfer between Accounts --------
    idempotency = str(uuid.uuid4())
    r = await client.post(
        f"/v1/transfer?to_account={user_2_id}",
        json={"amount": 10},
        headers={**headers_user_1, "idempotency-Key": idempotency},
    )
    print(UUID(user_2_id))
    print(user_2_id)
    print(f"Transfer response: {r.status_code} - {r.text}")
    assert r.status_code == 200, f"Transfer failed: {r.status_code}, {r.text}"
    transfer_data = r.json()
    assert "debit_id" in transfer_data
    assert "credit_id" in transfer_data
    assert "status" in transfer_data

    # -------- Balance check --------
    r = await client.get("/v1/accounts/balance", headers=headers_user_1)
    print(f"Final balance check: {r.status_code} - {r.text}")
    assert r.status_code == 200, f"Balance check failed: {r.status_code}, {r.text}"
    balance_data = r.json()
    assert "available" in balance_data
    assert "locked" in balance_data
    assert (
        Decimal(balance_data["available"]) >= 0
    ), f"Invalid available balance: {balance_data}"
    assert (
        Decimal(balance_data["locked"]) >= 0
    ), f"Invalid locked balance: {balance_data}"

    # -------- Admin view ledger --------
    r = await client.get(f"/v1/ledger?user_id={user_1_id}", headers=headers_admin)
    print(f"Ledger response: {r.status_code} - {r.text}")
    assert r.status_code == 200, f"Ledger fetch failed: {r.status_code}, {r.text}"
    ledger_entries = r.json()
    assert "total" in ledger_entries, f"Ledger response invalid: {ledger_entries}"

    print("All tests passed! Integration test completed successfully.")
