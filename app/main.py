from fastapi import FastAPI

from app.errors import Problem, add_error_handlers
from app.limits import BodyLimit
from app.logs import RequestLog, configure_logs
from app.routes import explanations, predictions, status
from app.services.ml_model import ModelDep

configure_logs()

# Instantiate a FastAPI class, the core of the application
app = FastAPI(
    title="Bike rentals ML predictor",
    version="1.0.0",
    # Read predictive model
    dependencies=[ModelDep],
    responses={"4XX": {"model": Problem, "description": "The request has a problem"}},
)
# 1,000 hours have between 190 and 290 KB, it depends on the spaces of the JSON
app.add_middleware(BodyLimit, max_bytes=512 * 1024)
app.add_middleware(RequestLog)
add_error_handlers(app)


# Defines a GET endpoint at the root path "/"
@app.get("/", tags=["Status"])
async def index() -> dict[str, str]:
    # Returns a simple JSON response with a message
    return {"message": "Bike rentals ML predictor (regressor)"}


app.include_router(predictions.router)
app.include_router(explanations.router)
app.include_router(status.router)
