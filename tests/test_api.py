import tomllib
from pathlib import Path

import pytest

from app.main import app
from app.models.rental_hour import EXAMPLE as HOUR
from app.services.ml_model import get_model, load_version

# The request of our examples, June 25, 2012 at 14:00
REQUEST = {
    "season": "Summer",
    "mnth": "June",
    "hr": 14,
    "holiday": "No",
    "weekday": "Monday",
    "workingday": "Yes",
    "weathersit": 1,
    "temp": 0.78,
    "atemp": 0.697,
    "hum": 0.43,
    "windspeed": 0.2537,
}


# Test the root endpoint
def test_index(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Bike rentals ML predictor (regressor)"}


# Test the /predict endpoint with a single row
def test_predict_rentals_single(client):
    payload = {
        "season": "Summer",
        "mnth": "June",
        "hr": 14,
        "holiday": "No",
        "weekday": "Monday",
        "workingday": "Yes",
        "weathersit": 1,
        "temp": 0.78,
        "atemp": 0.697,
        "hum": 0.43,
        "windspeed": 0.2537,
    }
    response = client.post("/predict", json=[payload])  # Send as a list of inputs
    assert response.status_code == 200  # 200 means request was successful
    assert "predictions" in response.json()
    assert isinstance(response.json()["predictions"], list)


# Test the /predict endpoint with multiple rows
def test_predict_rentals_multiple(client):
    payload = [
        {
            "season": "Summer",
            "mnth": "June",
            "hr": 14,
            "holiday": "No",
            "weekday": "Monday",
            "workingday": "Yes",
            "weathersit": 1,
            "temp": 0.78,
            "atemp": 0.697,
            "hum": 0.43,
            "windspeed": 0.2537,
        },
        {
            "season": "Summer",
            "mnth": "June",
            "hr": 9,
            "holiday": "No",
            "weekday": "Tuesday",
            "workingday": "Yes",
            "weathersit": 2,
            "temp": 0.65,
            "atemp": 0.62,
            "hum": 0.55,
            "windspeed": 0.19,
        },
    ]
    response = client.post("/predict", json=payload)
    assert response.status_code == 200
    assert "predictions" in response.json()
    assert isinstance(response.json()["predictions"], list)
    assert len(response.json()["predictions"]) == 2


# A type and a shape can be right while the number is wrong, so this test knows the number
def test_predict_gives_the_number_that_we_know(client):
    answer = client.post("/predict", json=[REQUEST]).json()
    assert answer["predictions"] == pytest.approx([254.43], abs=0.01)
    assert answer["model_version"] == "2.0.0"


# Going back to the previous version is our plan for a bad day, so we test it before that day
def test_the_prototype_can_come_back(client):
    app.dependency_overrides[get_model] = lambda: load_version("1.0.0")
    try:
        with type(client)(app) as other_client:
            answer = other_client.post("/predict", json=[REQUEST]).json()
            explanation = other_client.post("/v2/explain", json=HOUR)
    finally:
        app.dependency_overrides.clear()
    assert answer == {"predictions": [pytest.approx(225.756, abs=0.001)], "model_version": "1.0.0"}
    assert explanation.status_code == 200


# Invalid inputs
def test_invalid_numeric_values(client):
    data = [
        {
            "season": "Summer",
            "mnth": "June",
            "hr": -1,  # Invalid hour
            "holiday": "No",
            "weekday": "Monday",
            "workingday": "Yes",
            "weathersit": 1,
            "temp": -0.1,  # Invalid temp
            "atemp": 0.697,
            "hum": 0.43,
            "windspeed": 0.2537,
        }
    ]
    response = client.post("/predict", json=data)
    assert response.status_code == 422  # Validation error


# Empty POST
def test_empty_payload(client):
    # Sending an empty payload
    response = client.post("/predict", json=[])

    # Check the status code for a 422 Unprocessable Content (validation error)
    assert response.status_code == 422


# Two fields can be valid alone and impossible together
@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"season": "Winter", "mnth": "July"}, "July isn't a month of Winter"),
        ({"weekday": "Sunday"}, "workingday can't be 'Yes' on a Sunday"),
        ({"holiday": "Yes"}, "workingday can't be 'Yes' on a Monday with holiday 'Yes'"),
        ({"season": "summer"}, "season must be one of ('Winter', 'Spring', 'Summer', 'Fall')"),
        ({"weathersit": 7}, "Input should be 1, 2, 3 or 4"),
    ],
)
def test_impossible_requests(client, change, message):
    response = client.post("/predict", json=[{**REQUEST, **change}])
    assert response.status_code == 422
    assert message in response.json()["errors"][0]["detail"]


# The client fixes everything in one trip if the answer has all the errors
def test_the_answer_has_all_the_errors(client):
    requests = [REQUEST, {**REQUEST, "hr": 24}, {**REQUEST, "temp": 30, "mnth": "Juni"}]
    response = client.post("/predict", json=requests)
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json()["title"] == "Unprocessable Content"
    assert response.json()["detail"] == "3 values of the request aren't valid"
    places = [error["pointer"] for error in response.json()["errors"]]
    assert places == ["#/1/hr", "#/2/mnth", "#/2/temp"]


@pytest.mark.parametrize(
    ("method", "path", "content", "status"),
    [
        ("GET", "/nothing", None, 404),
        ("GET", "/predict", None, 405),
        ("POST", "/predict", b" " * 600_000, 413),
        ("POST", "/predict", (b" " * 100_000 for _ in range(6)), 413),
        ("POST", "/predict", b"[{", 422),
    ],
    ids=["unknown path", "wrong method", "too large", "too large in pieces", "broken JSON"],
)
def test_all_the_errors_have_the_same_shape(client, method, path, content, status):
    headers = {"content-type": "application/json"}
    response = client.request(method, path, content=content, headers=headers)
    assert response.status_code == status
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json().keys() == {"title", "status", "detail"}


def test_real_units_give_the_same_prediction(client):
    by_names = client.post("/predict", json=[REQUEST]).json()["predictions"][0]
    answer = client.post("/v2/predict", json=[HOUR]).json()
    prediction = answer["predictions"][0]
    assert prediction["rentals"] == pytest.approx(by_names, abs=0.05)
    assert prediction["low"] < prediction["rentals"] < prediction["high"]
    assert prediction["extrapolated"] is False
    assert answer["model_version"] == "2.0.0"


# In June, 18:00 in UTC is 14:00 in Washington
def test_the_time_zone_of_the_client(client):
    hours = [
        {**HOUR, "starts_at": time} for time in ("2012-06-25T14:20:00", "2012-06-25T18:20:00Z")
    ]
    here, there = client.post("/v2/predict", json=hours).json()["predictions"]
    assert here == there


def test_a_date_after_the_data_has_a_warning(client):
    hour = {**HOUR, "starts_at": "2026-06-22T14:00:00"}
    assert client.post("/v2/predict", json=[hour]).json()["predictions"][0]["extrapolated"] is True


@pytest.mark.parametrize(
    "change",
    [{"temperature_c": 84}, {"weather": "sunny"}, {"feels_like": 31}, {"starts_at": "2050-01-01"}],
    ids=["Fahrenheit", "unknown weather", "unknown field", "too far"],
)
def test_invalid_hours(client, change):
    assert client.post("/v2/explain", json={**HOUR, **change}).status_code == 422


def test_health_and_model_say_the_version(client):
    assert client.get("/health").json() == {"status": "ok", "model_version": "2.0.0"}
    assert client.get("/model").json()["exam"]["rmse"] < 70


def test_the_documentation_has_our_errors(client):
    schema = client.get("/openapi.json").json()
    problem = schema["paths"]["/predict"]["post"]["responses"]["4XX"]["content"]
    assert problem["application/json"]["schema"] == {"$ref": "#/components/schemas/Problem"}


def test_the_api_and_the_project_have_the_same_version():
    project = tomllib.loads(Path("pyproject.toml").read_text())["project"]
    assert app.version == project["version"]
