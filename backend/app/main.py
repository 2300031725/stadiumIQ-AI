from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.routers import auth, stadium, navigation, volunteers, incidents, ai
from app.security import rate_limit_dependency

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="GenAI Smart Stadium Assistant backend for FIFA World Cup 2026",
    version="1.0.0"
)

# CORS configuration - Load from settings for strict CORS compliance
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers with global sliding window rate limiter
app.include_router(auth.router, prefix=settings.API_V1_STR, dependencies=[Depends(rate_limit_dependency)])
app.include_router(stadium.router, prefix=settings.API_V1_STR, dependencies=[Depends(rate_limit_dependency)])
app.include_router(navigation.router, prefix=settings.API_V1_STR, dependencies=[Depends(rate_limit_dependency)])
app.include_router(volunteers.router, prefix=settings.API_V1_STR, dependencies=[Depends(rate_limit_dependency)])
app.include_router(incidents.router, prefix=settings.API_V1_STR, dependencies=[Depends(rate_limit_dependency)])
app.include_router(ai.router, prefix=settings.API_V1_STR, dependencies=[Depends(rate_limit_dependency)])

@app.get("/")
def read_root():
    return {
        "message": f"Welcome to the {settings.PROJECT_NAME} API!",
        "version": "1.0.0",
        "docs_url": "/docs"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
