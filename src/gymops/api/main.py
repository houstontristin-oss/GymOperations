from fastapi import FastAPI

from gymops.api.reconciliation import router
from gymops.api.reporting import router as reporting_router
from gymops.api.reviews import router as reviews_router
from gymops.api.synchronization import (
    router as synchronization_router,
)
from gymops.api.vendor_reconciliation import (
    router as vendor_router,
)

app = FastAPI(
    title="GymOperations API",
    description="Gym management systems integration and workflow automation",
    version="0.1.0",
)

app.include_router(router)
app.include_router(reviews_router)
app.include_router(vendor_router)
app.include_router(synchronization_router)
app.include_router(reporting_router)


@app.get("/health", tags=["System"])
def health_check() -> dict[str, str]:
    return {
        "status": "healthy",
        "service": "gym-operations",
    }
