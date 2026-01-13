import os
import uuid
import pytest
from fastapi.testclient import TestClient
from httpx import AsyncClient, ASGITransport

# make sure your `app` import path is correct
from api import app

# ----------------------------
# Shared clients
# ----------------------------

client = TestClient(app)
transport = ASGITransport(app=app)

# ----------------------------
# Health check
# ----------------------------

@pytest.mark.parametrize("endpoint, expected_status", [
    ("/health", 200),
])
def test_health(endpoint, expected_status):
    response = client.get(endpoint)
    assert response.status_code == expected_status
    assert response.json().get("status") == "ok"

# ----------------------------
# Auth flow
# ----------------------------

def test_signup_and_login_and_logout():
    random_user = f"user_{uuid.uuid4().hex[:6]}"

    signup_payload = {
        "username": random_user,
        "email": f"{random_user}@test.com",
        # strong password to satisfy backend validation
        "password": "TestPass123!@#"
    }

    # signup
    resp = client.post("/api/signup", json=signup_payload)
    assert resp.status_code == 200, resp.text
    assert "user_id" in resp.json()

    # login
    login_resp = client.post("/api/login", json={
        "username": random_user,
        "password": "TestPass123!@#"
    })
    assert login_resp.status_code == 200, login_resp.text
    assert "session_token" in login_resp.json()

    token = login_resp.json()["session_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # verify session
    verify_resp = client.get("/api/verify-session", headers=headers)
    assert verify_resp.status_code == 200
    assert verify_resp.json().get("valid") is True

    # logout
    logout_resp = client.post("/api/logout", headers=headers)
    assert logout_resp.status_code == 200
    assert logout_resp.json().get("message") == "Logged out successfully"

# ----------------------------
# Async tests
# ----------------------------

@pytest.mark.asyncio
async def test_user_info_and_session_behavior():
    async with AsyncClient(
        transport=transport,
        base_url="http://test"
    ) as async_client:
        r = await async_client.get("/api/user-info")
        assert r.status_code == 401

@pytest.mark.asyncio
async def test_inference_endpoints():
    async with AsyncClient(
        transport=transport,
        base_url="http://test"
    ) as async_client:
        inf_resp = await async_client.post(
            "/api/inference",
            json={"visit_reason": "Test reason for visit"}
        )
        assert inf_resp.status_code == 200
        assert "inference" in inf_resp.json()

        compare_resp = await async_client.post(
            "/api/compare-models",
            json={"visit_reason": "Test reason for visit"}
        )
        assert compare_resp.status_code == 200
        assert "results" in compare_resp.json()

@pytest.mark.asyncio
async def test_excel_endpoints():
    async with AsyncClient(
        transport=transport,
        base_url="http://test"
    ) as async_client:
        list_resp = await async_client.get("/api/excel-data")
        assert list_resp.status_code == 200

        vlm_list_resp = await async_client.get("/api/vlm-excel-data")
        assert vlm_list_resp.status_code == 200

@pytest.mark.asyncio
async def test_vlm_upload_and_serve(tmp_path):
    img_path = tmp_path / "dummy.png"
    img_path.write_bytes(os.urandom(512))

    async with AsyncClient(
        transport=transport,
        base_url="http://test"
    ) as async_client:
        with open(img_path, "rb") as f:
            files = {"image": ("dummy.png", f, "image/png")}
            upload_resp = await async_client.post(
                "/api/vlm-upload-image",
                files=files
            )

        assert upload_resp.status_code == 200, upload_resp.text
        data = upload_resp.json()
        assert "image_path" in data
        assert "filename" in data

        filename = data["filename"]
        serve_resp = await async_client.get(f"/uploads/{filename}")
        assert serve_resp.status_code == 200
        assert serve_resp.headers["content-type"].startswith("image/")

@pytest.mark.asyncio
async def test_vlm_inference_failure_cases():
    async with AsyncClient(
        transport=transport,
        base_url="http://test"
    ) as async_client:
        bad_resp = await async_client.post("/api/vlm-inference", json={})
        assert bad_resp.status_code == 422

        bad_c_resp = await async_client.post("/api/vlm-compare-models", json={})
        assert bad_c_resp.status_code == 422
