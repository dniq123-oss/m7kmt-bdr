from pydantic import BaseModel, HttpUrl, Field
from typing import Optional

class RenderRequest(BaseModel):
    url: HttpUrl
    format: str = Field("png", pattern="^(png|jpeg|webp)$")
    quality: Optional[int] = Field(None, ge=0, le=100)
    full_page: bool = False
    width: int = Field(1280, ge=320, le=3840)
    height: int = Field(800, ge=240, le=2160)
    device_scale_factor: float = Field(1.0, ge=0.5, le=3.0)
    wait_until: str = Field("networkidle",
                            pattern="^(load|domcontentloaded|networkidle|commit)$")
    wait_for_selector: Optional[str] = None
    delay_ms: int = Field(0, ge=0, le=30000)
    timeout_ms: int = Field(30000, ge=1000, le=120000)
    dark_mode: bool = False
    locale: str = "en-US"
    timezone: str = "UTC"
    user_agent: Optional[str] = None
    device: Optional[str] = None
    block_resources: list[str] = Field(default_factory=list)
    inject_css: Optional[str] = None
    execute_js: Optional[str] = None
    headers: Optional[dict] = None
    cookies: Optional[list[dict]] = None
    hide_scrollbars: bool = True
    scroll_to_bottom: bool = False

class PDFRequest(RenderRequest):
    landscape: bool = False
    print_background: bool = True
    paper_format: str = "A4"