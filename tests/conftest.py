from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.engine import RAGEngine
from app.main import app


@pytest.fixture(scope="session")
def engine() -> RAGEngine:
    return RAGEngine()


@pytest.fixture(scope="session")
def client() -> TestClient:
    with TestClient(app) as test_client:
        yield test_client
