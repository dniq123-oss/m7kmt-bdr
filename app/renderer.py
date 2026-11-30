import asyncio
from playwright.async_api import async_playwright, Browser, Playwright, devices

class Renderer:
    def __init__(self, max_concurrency: int = 4):
        self._pw: Playwright | None = None
        self._browser: Browser | None = None
        self._sem = asyncio.Semaphore(max_concurrency)

    async def start(self):
        self._pw = await async_playwright().start()
        self._browser = await self._pw.chromium.launch(
            headless=True,
            args=[
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--disable-gpu",
                "--disable-blink-features=AutomationControlled",
                "--disable-features=IsolateOrigins,site-per-process",
            ],
        )

    async def stop(self):
        if self._browser:
            await self._browser.close()
        if self._pw:
            await self._pw.stop()

    async def _new_context(self, req):
        if req.device and req.device in devices:
            ctx_opts = {**devices[req.device]}
        else:
            ctx_opts = {
                "viewport": {"width": req.width, "height": req.height},
                "device_scale_factor": req.device_scale_factor,
            }

        ctx_opts.update({
            "locale": req.locale,
            "timezone_id": req.timezone,
            "color_scheme": "dark" if req.dark_mode else "light",
        })
        if req.user_agent:
            ctx_opts["user_agent"] = req.user_agent
        if req.headers:
            ctx_opts["extra_http_headers"] = req.headers

        ctx = await self._browser.new_context(**ctx_opts)

        if req.cookies:
            await ctx.add_cookies(req.cookies)

        if req.block_resources:
            blocked = set(req.block_resources)
            async def route_handler(route, request):
                if request.resource_type in blocked:
                    await route.abort()
                else:
                    await route.continue_()
            await ctx.route("**/*", route_handler)

        return ctx

    async def _prepare(self, page, req):
        await page.goto(str(req.url),
                        wait_until=req.wait_until,
                        timeout=req.timeout_ms)

        if req.wait_for_selector:
            await page.wait_for_selector(req.wait_for_selector,
                                         timeout=req.timeout_ms)

        if req.hide_scrollbars:
            await page.add_style_tag(
                content="::-webkit-scrollbar{display:none}"
                        "html{scrollbar-width:none}"
                        "body{-ms-overflow-style:none}"
            )

        if req.inject_css:
            await page.add_style_tag(content=req.inject_css)

        if req.scroll_to_bottom:
            await page.evaluate("""
                async () => {
                    await new Promise((resolve) => {
                        let total = 0;
                        const dist = 300;
                        const timer = setInterval(() => {
                            window.scrollBy(0, dist);
                            total += dist;
                            if (total >= document.body.scrollHeight) {
                                clearInterval(timer);
                                resolve();
                            }
                        }, 60);
                    });
                }
            """)

        if req.execute_js:
            await page.evaluate(req.execute_js)

        if req.delay_ms:
            await page.wait_for_timeout(req.delay_ms)

    async def render_image(self, req) -> bytes:
        async with self._sem:
            ctx = await self._new_context(req)
            page = await ctx.new_page()
            try:
                await self._prepare(page, req)
                kwargs = {"type": req.format, "full_page": req.full_page}
                if req.format in ("jpeg", "webp") and req.quality is not None:
                    kwargs["quality"] = req.quality
                return await page.screenshot(**kwargs)
            finally:
                await ctx.close()

    async def render_pdf(self, req) -> bytes:
        async with self._sem:
            ctx = await self._new_context(req)
            page = await ctx.new_page()
            try:
                await self._prepare(page, req)
                return await page.pdf(
                    format=req.paper_format,
                    landscape=req.landscape,
                    print_background=req.print_background,
                )
            finally:
                await ctx.close()