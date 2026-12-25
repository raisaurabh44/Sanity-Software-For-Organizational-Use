"""
Sanity Software frontend deployment smoke tests.

Run from the repository root:
    pip install -r requirements.txt
    pytest -q tests/test_frontend_smoke.py

Override endpoints when testing another deployment:
    FRONTEND_URL=https://your-frontend.onrender.com
    DASHBOARD_API_URL=https://your-api.onrender.com
"""
import os

import requests

FRONTEND_URL = os.getenv(
    "FRONTEND_URL",
    "https://sanity-software-frontend.onrender.com",
).rstrip("/")
API_URL = os.getenv(
    "DASHBOARD_API_URL",
    "https://sanity-software-api.onrender.com",
).rstrip("/")
TIMEOUT_SECONDS = 30


def test_frontend_root_page_responds():
    """The Streamlit home page should be served successfully."""
    response = requests.get(f"{FRONTEND_URL}/", timeout=TIMEOUT_SECONDS)
    assert response.status_code == 200, (
        f"Frontend returned HTTP {response.status_code}: {response.text[:500]}"
    )
    assert "streamlit" in response.text.lower(), (
        "The response did not look like a Streamlit application page."
    )


def test_streamlit_health_endpoint_is_healthy():
    """Render's Streamlit health endpoint should return HTTP 200."""
    response = requests.get(
        f"{FRONTEND_URL}/_stcore/health",
        timeout=TIMEOUT_SECONDS,
    )
    assert response.status_code == 200, (
        f"Streamlit health check returned HTTP {response.status_code}: "
        f"{response.text[:500]}"
    )


def test_backend_health_endpoint_is_healthy():
    """The frontend's configured FastAPI backend should be reachable."""
    response = requests.get(f"{API_URL}/health", timeout=TIMEOUT_SECONDS)
    assert response.status_code == 200, (
        f"Backend health check returned HTTP {response.status_code}: "
        f"{response.text[:500]}"
    )


def test_frontend_backend_data_endpoints_are_reachable():
    """The dashboard's initial application and run-history requests should work."""
    for endpoint in ("/applications", "/runs"):
        response = requests.get(f"{API_URL}{endpoint}", timeout=TIMEOUT_SECONDS)
        assert response.status_code == 200, (
            f"Backend endpoint {endpoint} returned HTTP {response.status_code}: "
            f"{response.text[:500]}"
        )
        assert response.headers.get("content-type", "").lower().startswith(
            "application/json"
        ), f"Backend endpoint {endpoint} did not return JSON."
