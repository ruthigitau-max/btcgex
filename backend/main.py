import os
import sys
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

# Add the parent directory to sys.path to import existing modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.routers import gex, amt, microstructure, dashboard

from contextlib import asynccontextmanager
from backend.worker import worker

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Start background data worker
    await worker.start()
    yield
    # Shutdown: Stop background worker
    await worker.stop()

app = FastAPI(
    title="BTC GEX Terminal API",
    description="Professional-grade market microstructure and dealer positioning API.",
    version="3.0.0",
    lifespan=lifespan
)

# Enable CORS for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register Modular Routers
app.include_router(gex.router)
app.include_router(amt.router)
app.include_router(microstructure.router)
app.include_router(dashboard.router)

@app.get("/")
async def root():
    return {
        "status": "ONLINE",
        "subsystems": {
            "gex": "ACTIVE",
            "amt": "ACTIVE",
            "microstructure": "ACTIVE"
        },
        "version": "3.0.0"
    }

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
