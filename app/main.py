import os
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Header, HTTPException, Depends
from fastapi.responses import Response, FileResponse
from fastapi.staticfiles import StaticFiles
from .renderer import Renderer
from .models import RenderRequest, PDFRequest

API_KEY = os.getenv("API_KEY", "")
MAX_CONCURRENCY = int(os.getenv("MAX_CONCURRENCY", "4"))
STATIC_DIR = Path(__file__).parent / "static"

renderer = Renderer(max_concurrency=MAX_CONCURRENCY)

@asynccontextmanager
async def lifespan(app):
    await renderer.start()
    yield
    await renderer.stop()

app = FastAPI(lifespan=lifespan, title="Browser Render API")

def auth(x_api_key: str = Header(None)):
    # اتركه مفتوح للـ UI — الحماية الحقيقية في /render و /pdf
    if API_KEY and x_api_key != API_KEY:
        raise HTTPException(401, "invalid api key")

MIME = {"png": "image/png", "jpeg": "image/jpeg", "webp": "image/webp"}

@app.get("/health")
async def health():
    return {"ok": True, "service": "browser-render"}

@app.get("/")
async def index():
    return FileResponse(STATIC_DIR / "index.html")

@app.get("/config")
async def config():
    # يعرض الـ UI إذا الـ API محمي (بدون كشف المفتاح)
    return {"auth_required": bool(API_KEY)}

@app.post("/render", dependencies=[Depends(auth)])
async def render(req: RenderRequest):
    try:
        data = await renderer.render_image(req)
    except Exception as e:
        raise HTTPException(500, str(e))
    return Response(content=data, media_type=MIME[req.format])

@app.post("/pdf", dependencies=[Depends(auth)])
async def pdf(req: PDFRequest):
    try:
        data = await renderer.render_pdf(req)
    except Exception as e:
        raise HTTPException(500, str(e))
    return Response(content=data, media_type="application/pdf")

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")