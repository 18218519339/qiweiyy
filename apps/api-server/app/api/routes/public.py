from __future__ import annotations

from html import escape

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse


api_router = APIRouter(prefix="/public", tags=["public"])
page_router = APIRouter(tags=["public"])


@api_router.get("/group-directory")
def list_public_group_directory(request: Request):
    pipeline = request.app.state.pipeline_service
    return {"items": [item.model_dump(mode="json") for item in pipeline.list_public_group_directory()]}


@page_router.get("/directory/groups", response_class=HTMLResponse, name="render_group_directory_page")
def render_group_directory_page(request: Request):
    pipeline = request.app.state.pipeline_service
    items = pipeline.list_public_group_directory()
    grouped = {
        "B": [item for item in items if item.segment == "B"],
        "C": [item for item in items if item.segment == "C"],
    }

    def render_cards(segment_items):
        if not segment_items:
            return '<div class="empty">暂未开放该分组入口</div>'
        return "".join(
            [
                (
                    '<article class="card">'
                    f'<div class="eyebrow">{escape(item.category_label)}</div>'
                    f'<h3>{escape(item.group_name)}</h3>'
                    f'<img src="{escape(item.qr_code_url)}" alt="{escape(item.group_name)} 二维码" loading="lazy" />'
                    f'<p>{escape(item.notes or "扫码进入对应需求群")}</p>'
                    "</article>"
                )
                for item in segment_items
            ]
        )

    return HTMLResponse(
        """
<!doctype html>
<html lang="zh-CN">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>需求群导航</title>
    <style>
      :root {
        color-scheme: light;
        --bg: #f7f6f2;
        --panel: rgba(255, 255, 255, 0.92);
        --text: #1d1d1f;
        --muted: #5b5f63;
        --line: rgba(29, 29, 31, 0.08);
        --accent: #1e6b52;
        --accent-soft: #d8efe5;
      }
      * { box-sizing: border-box; }
      body {
        margin: 0;
        font-family: "PingFang SC", "Noto Sans SC", sans-serif;
        color: var(--text);
        background:
          radial-gradient(circle at top left, #fff5d6 0, transparent 26%),
          radial-gradient(circle at top right, #d8efe5 0, transparent 24%),
          linear-gradient(180deg, #fbfaf7 0%, var(--bg) 100%);
      }
      main {
        width: min(1100px, calc(100vw - 32px));
        margin: 0 auto;
        padding: 32px 0 48px;
      }
      .hero {
        background: var(--panel);
        border: 1px solid var(--line);
        border-radius: 28px;
        padding: 28px 22px;
        box-shadow: 0 20px 50px rgba(31, 42, 38, 0.08);
      }
      .hero h1 {
        margin: 0 0 10px;
        font-size: clamp(30px, 5vw, 52px);
        line-height: 1.02;
      }
      .hero p {
        margin: 0;
        color: var(--muted);
        font-size: 15px;
        line-height: 1.7;
      }
      section { margin-top: 24px; }
      .section-title {
        display: flex;
        align-items: center;
        gap: 10px;
        margin-bottom: 12px;
      }
      .section-title span {
        display: inline-flex;
        padding: 6px 12px;
        border-radius: 999px;
        background: var(--accent-soft);
        color: var(--accent);
        font-weight: 700;
      }
      .grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
        gap: 14px;
      }
      .card {
        background: var(--panel);
        border: 1px solid var(--line);
        border-radius: 22px;
        padding: 18px;
        box-shadow: 0 12px 32px rgba(31, 42, 38, 0.06);
      }
      .eyebrow {
        color: var(--accent);
        font-size: 12px;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
      }
      .card h3 {
        margin: 10px 0 12px;
        font-size: 18px;
        line-height: 1.35;
      }
      .card img {
        display: block;
        width: 100%;
        aspect-ratio: 1 / 1;
        object-fit: cover;
        border-radius: 18px;
        background: #f2f3f5;
        border: 1px solid var(--line);
      }
      .card p {
        margin: 12px 0 0;
        color: var(--muted);
        font-size: 14px;
        line-height: 1.6;
      }
      .empty {
        padding: 18px;
        border-radius: 18px;
        background: rgba(255, 255, 255, 0.76);
        border: 1px dashed var(--line);
        color: var(--muted);
      }
    </style>
  </head>
  <body>
    <main>
      <section class="hero">
        <h1>需求群导航</h1>
        <p>请选择对应品类群并扫码进群。若二维码失效，请联系对接同事获取最新群入口。</p>
      </section>
      <section>
        <div class="section-title"><span>B</span><h2>B端需求群</h2></div>
        <div class="grid">"""
        + render_cards(grouped["B"])
        + """</div>
      </section>
      <section>
        <div class="section-title"><span>C</span><h2>C端需求群</h2></div>
        <div class="grid">"""
        + render_cards(grouped["C"])
        + """</div>
      </section>
    </main>
  </body>
</html>
""".strip()
    )
