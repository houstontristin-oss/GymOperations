from fastapi import FastAPI

app = FastAPI(
    title="GymOperations API",
    description="Gym management systems integration and workflow automation",
    version="0.1.0",
)


@app.get("/health", tags=["System"])
def health_check() -> dict[str, str]:
    return {
        "status": "healthy",
        "service": "gym-operations",
    }