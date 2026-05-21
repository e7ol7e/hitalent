from fastapi import FastAPI

from app.api.routes import api_router
from app.core.logging import configure_logging

configure_logging()

app = FastAPI(
    title="Organization Structure API",
    description="API for departments, employees, department tree reads, moves and deletion modes.",
    version="0.1.0",
)
app.include_router(api_router)


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok"}

