from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from database import init_db
from routers import (
    anomaly,
    auth as auth_router,
    dashboard,
    demo,
    geofence,
    reports,
    sos,
    tourist_id,
    zones as zones_router,
)

@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Tourist Safety System — PWP: Programming With Python",
    description=(
        "Tourist safety monitoring, dual verification, signed Digital IDs, "
        "geo-fencing, anomaly checks, and incident response."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(tourist_id.router)
app.include_router(geofence.router)
app.include_router(anomaly.router)
app.include_router(sos.router)
app.include_router(dashboard.router)
app.include_router(auth_router.router)
app.include_router(zones_router.router)
app.include_router(reports.router)
app.include_router(demo.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}


async def unknown_api_response(path: str):
    return JSONResponse(
        status_code=404,
        content={"detail": "API route not found", "status": 404, "path": f"/api/{path}"},
    )


@app.get("/api/{path:path}", include_in_schema=False)
async def unknown_api_get(path: str):
    return await unknown_api_response(path)


@app.post("/api/{path:path}", include_in_schema=False)
async def unknown_api_post(path: str):
    return await unknown_api_response(path)


@app.put("/api/{path:path}", include_in_schema=False)
async def unknown_api_put(path: str):
    return await unknown_api_response(path)


@app.patch("/api/{path:path}", include_in_schema=False)
async def unknown_api_patch(path: str):
    return await unknown_api_response(path)


@app.delete("/api/{path:path}", include_in_schema=False)
async def unknown_api_delete(path: str):
    return await unknown_api_response(path)


@app.options("/api/{path:path}", include_in_schema=False)
async def unknown_api_options(path: str):
    return await unknown_api_response(path)


app.mount("/", StaticFiles(directory="../frontend", html=True), name="frontend")

FRONTEND_DIR = Path(__file__).parent.parent / "frontend"


@app.exception_handler(404)
async def custom_not_found(request: Request, _exc):
    if request.url.path.startswith("/api/"):
        return JSONResponse(
            status_code=404,
            content={"detail": "API route not found", "status": 404},
        )

    accept = request.headers.get("accept", "")
    if "text/html" in accept or not accept:
        custom_404 = FRONTEND_DIR / "404.html"
        if custom_404.exists():
            return FileResponse(custom_404, status_code=404)

    return JSONResponse(status_code=404, content={"detail": "Not found"})
