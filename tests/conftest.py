import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.ml_model import RentalModel, load_version


@pytest.fixture(scope="session")
def client():
    # The model loads when the app starts, and the app starts inside this "with"
    with TestClient(app) as client:
        yield client


@pytest.fixture(scope="session")
def prototype() -> RentalModel:
    return load_version("1.0.0")


@pytest.fixture(scope="session")
def new_model() -> RentalModel:
    return load_version("2.0.0")
