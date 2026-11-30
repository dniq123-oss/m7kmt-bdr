(() => {
  const $ = (id) => document.getElementById(id);

  const els = {
    url: $("url"),
    format: $("format"),
    quality: $("quality"),
    width: $("width"),
    height: $("height"),
    device: $("device"),
    locale: $("locale"),
    timezone: $("timezone"),
    wait_until: $("wait_until"),
    delay_ms: $("delay_ms"),
    timeout_ms: $("timeout_ms"),
    wait_for_selector: $("wait_for_selector"),
    full_page: $("full_page"),
    dark_mode: $("dark_mode"),
    hide_scrollbars: $("hide_scrollbars"),
    scroll_to_bottom: $("scroll_to_bottom"),
    print_background: $("print_background"),
    landscape: $("landscape"),
    inject_css: $("inject_css"),
    execute_js: $("execute_js"),
    api_key: $("api_key"),
    render_btn: $("render_btn"),
    status: $("status"),
    info: $("info"),
    preview: $("preview_body"),
    download: $("download"),
    copy_curl: $("copy_curl"),
    log: $("log"),
  };

  let lastBlobUrl = null;

  function setStatus(text, kind = "") {
    els.status.textContent = text;
    els.status.className = "status " + kind;
  }

  function log(msg, kind = "") {
    const d = document.createElement("div");
    d.className = "entry " + kind;
    const t = new Date().toLocaleTimeString();
    d.textContent = `[${t}] ${msg}`;
    els.log.appendChild(d);
    els.log.scrollTop = els.log.scrollHeight;
  }

  function blockedResources() {
    return Array.from(document.querySelectorAll(".block:checked"))
      .map((c) => c.value);
  }

  function buildPayload() {
    const fmt = els.format.value;
    const payload = {
      url: els.url.value.trim(),
      format: fmt === "pdf" ? "png" : fmt,
      width: parseInt(els.width.value, 10),
      height: parseInt(els.height.value, 10),
      wait_until: els.wait_until.value,
      delay_ms: parseInt(els.delay_ms.value, 10) || 0,
      timeout_ms: parseInt(els.timeout_ms.value, 10) || 30000,
      dark_mode: els.dark_mode.checked,
      hide_scrollbars: els.hide_scrollbars.checked,
      scroll_to_bottom: els.scroll_to_bottom.checked,
      full_page: els.full_page.checked,
      locale: els.locale.value.trim() || "en-US",
      timezone: els.timezone.value.trim() || "UTC",
      block_resources: blockedResources(),
    };

    if (els.device.value) payload.device = els.device.value;
    if (els.wait_for_selector.value.trim())
      payload.wait_for_selector = els.wait_for_selector.value.trim();
    if (els.inject_css.value.trim())
      payload.inject_css = els.inject_css.value;
    if (els.execute_js.value.trim())
      payload.execute_js = els.execute_js.value;

    if (fmt === "jpeg" || fmt === "webp") {
      const q = parseInt(els.quality.value, 10);
      if (!Number.isNaN(q)) payload.quality = q;
    }

    // PDF extras
    if (fmt === "pdf") {
      payload.landscape = els.landscape.checked;
      payload.print_background = els.print_background.checked;
    }

    return { payload, fmt };
  }

  function headerObj() {
    const h = { "Content-Type": "application/json" };
    const k = els.api_key.value.trim();
    if (k) h["X-API-Key"] = k;
    return h;
  }

  function showImage(blob) {
    if (lastBlobUrl) URL.revokeObjectURL(lastBlobUrl);
    lastBlobUrl = URL.createObjectURL(blob);
    els.preview.innerHTML = "";
    const img = document.createElement("img");
    img.src = lastBlobUrl;
    img.onload = () => {
      els.info.textContent =
        `${img.naturalWidth}×${img.naturalHeight} • ${(blob.size / 1024).toFixed(1)} KB`;
    };
    els.preview.appendChild(img);
    els.download.href = lastBlobUrl;
    els.download.classList.remove("disabled");
  }

  function showPDF(blob) {
    if (lastBlobUrl) URL.revokeObjectURL(lastBlobUrl);
    lastBlobUrl = URL.createObjectURL(blob);
    els.preview.innerHTML = "";
    const iframe = document.createElement("iframe");
    iframe.src = lastBlobUrl;
    els.preview.appendChild(iframe);
    els.info.textContent = `PDF • ${(blob.size / 1024).toFixed(1)} KB`;
    els.download.href = lastBlobUrl;
    els.download.classList.remove("disabled");
  }

  async function doRender() {
    const { payload, fmt } = buildPayload();

    if (!payload.url) {
      log("الرابط مطلوب", "err");
      setStatus("خطأ", "err");
      return;
    }

    els.render_btn.disabled = true;
    setStatus("جاري الرندر…", "busy");
    const t0 = performance.now();
    log(`→ ${fmt.toUpperCase()} ${payload.url}`);

    try {
      const endpoint = fmt === "pdf" ? "/pdf" : "/render";
      const res = await fetch(endpoint, {
        method: "POST",
        headers: headerObj(),
        body: JSON.stringify(payload),
      });

      if (!res.ok) {
        let msg = `HTTP ${res.status}`;
        try {
          const j = await res.json();
          msg += " — " + (j.detail || JSON.stringify(j));
        } catch {
          msg += " — " + (await res.text()).slice(0, 200);
        }
        throw new Error(msg);
      }

      const blob = await res.blob();
      const ms = Math.round(performance.now() - t0);

      if (fmt === "pdf") showPDF(blob);
      else showImage(blob);

      els.download.download =
        `render-${Date.now()}.${fmt === "pdf" ? "pdf" : fmt}`;
      setStatus("تم", "ok");
      log(`✓ تم في ${ms}ms • ${(blob.size / 1024).toFixed(1)} KB`, "ok");
    } catch (e) {
      setStatus("فشل", "err");
      log("✗ " + e.message, "err");
    } finally {
      els.render_btn.disabled = false;
    }
  }

  function copyCurl() {
    const { payload, fmt } = buildPayload();
    const endpoint = fmt === "pdf" ? "/pdf" : "/render";
    const key = els.api_key.value.trim();
    const keyHeader = key ? `\n  -H "X-API-Key: ${key}"` : "";
    const ext = fmt === "pdf" ? "pdf" : payload.format;
    const cmd =
      `curl -X POST ${location.origin}${endpoint} \\\n` +
      `  -H "Content-Type: application/json"${keyHeader} \\\n` +
      `  -d '${JSON.stringify(payload)}' \\\n` +
      `  -o out.${ext}`;
    navigator.clipboard.writeText(cmd).then(
      () => log("✓ curl نُسخ إلى الحافظة", "ok"),
      () => log("✗ فشل النسخ", "err")
    );
  }

  els.render_btn.addEventListener("click", doRender);
  els.copy_curl.addEventListener("click", copyCurl);

  els.url.addEventListener("keydown", (e) => {
    if (e.key === "Enter") doRender();
  });

  els.format.addEventListener("change", () => {
    const isPdf = els.format.value === "pdf";
    els.quality.parentElement.style.opacity = isPdf ? "0.4" : "1";
    els.quality.disabled = isPdf;
  });

  // عرض حالة الحماية
  fetch("/config")
    .then((r) => r.json())
    .then((c) => {
      if (c.auth_required)
        log("الخدمة محمية — أدخل API Key قبل الرندر");
      else
        log("جاهز — لا حماية");
    })
    .catch(() => log("تعذر قراءة /config", "err"));
})();