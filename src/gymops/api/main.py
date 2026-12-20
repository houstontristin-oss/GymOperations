from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from gymops.api.reconciliation import router
from gymops.api.reporting import router as reporting_router
from gymops.api.reviews import router as reviews_router
from gymops.api.synchronization import (
    router as synchronization_router,
)
from gymops.api.vendor_reconciliation import (
    router as vendor_router,
)
from gymops.services.demo import demo_mode_enabled

app = FastAPI(
    title="GymOperations API",
    description="Gym management systems integration and workflow automation",
    version = "1.0.0",
)


@app.middleware("http")
async def protect_public_demo(request: Request, call_next):
    if (
        demo_mode_enabled()
        and request.method not in {"GET", "HEAD", "OPTIONS"}
    ):
        return JSONResponse(
            status_code=403,
            content={
                "detail": "Public demonstration is read-only."
            },
        )

    return await call_next(request)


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


@app.get("/demo-mode", tags=["System"])
def demo_status() -> dict[str, bool]:
    return {
        "enabled": demo_mode_enabled(),
    }