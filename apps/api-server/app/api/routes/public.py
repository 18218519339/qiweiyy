from __future__ import annotations

from html import escape

from fastapi import APIRouter, HTTPException, Request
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

    def render_links(segment_items):
        if not segment_items:
            return '<div class="empty">暂未开放该分组入口</div>'
        rendered_items: list[str] = []
        for item in segment_items:
            icon_text = (item.category_label or item.segment)[:2].upper()
            rendered_items.append(
                '<a class="group-link" href="'
                f'{escape(request.app.url_path_for("render_group_directory_entry_page", entry_id=item.entry_id))}'
                '">'
                f'<span class="group-link-icon">{escape(icon_text)}</span>'
                '<span class="group-link-copy">'
                f'<span class="group-link-title">{escape(item.group_name)}</span>'
                '<span class="group-link-hint">点击查看群二维码</span>'
                "</span>"
                '<span class="group-link-arrow" aria-hidden="true">›</span>'
                "</a>"
            )
        return "".join(rendered_items)

    body = (
        '<section class="hero hero-list">'
        "<h1>需求群导航</h1>"
        "<p>请先选择需求方向，再进入对应二维码页面扫码进群。</p>"
        "</section>"
        '<section class="list-section">'
        '<div class="section-title"><span>B</span><h2>B端需求群</h2></div>'
        f'<div class="section-shell"><div class="link-list">{render_links(grouped["B"])}</div></div>'
        "</section>"
        '<section class="list-section">'
        '<div class="section-title"><span>C</span><h2>C端需求群</h2></div>'
        f'<div class="section-shell"><div class="link-list">{render_links(grouped["C"])}</div></div>'
        "</section>"
    )
    return HTMLResponse(_render_page("需求群导航", body))


@page_router.get("/directory/groups/{entry_id}", response_class=HTMLResponse, name="render_group_directory_entry_page")
def render_group_directory_entry_page(request: Request, entry_id: str):
    pipeline = request.app.state.pipeline_service
    try:
        item = pipeline.get_public_group_directory_entry(entry_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="group directory entry not found") from exc

    notes = item.notes or "请使用微信或企业微信扫码进群，如二维码失效请联系对接同事更新。"
    body = (
        '<section class="hero compact">'
        f'<a class="back-link" href="{escape(request.app.url_path_for("render_group_directory_page"))}">返回群导航</a>'
        f'<div class="eyebrow">{escape(item.category_label)}</div>'
        f"<h1>{escape(item.group_name)}</h1>"
        f"<p>{escape(notes)}</p>"
        "</section>"
        '<section class="qr-shell">'
        '<div class="qr-card">'
        f'<img src="{escape(item.qr_code_url)}" alt="{escape(item.group_name)} 二维码" loading="lazy" />'
        "<p>长按保存或直接扫码，即可进入对应需求群。</p>"
        "</div>"
        "</section>"
    )
    return HTMLResponse(_render_page(item.group_name, body))


def _render_page(title: str, body: str) -> str:
    return f"""
<!doctype html>
<html lang="zh-CN">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>{escape(title)}</title>
    <style>
      :root {{
        color-scheme: light;
        --bg: #f5f1e8;
        --panel: rgba(255, 255, 255, 0.94);
        --text: #1b1e1f;
        --muted: #65706d;
        --line: rgba(27, 30, 31, 0.08);
        --accent: #175c48;
        --accent-soft: #dff1ea;
        --shadow: 0 18px 40px rgba(24, 37, 34, 0.08);
      }}
      * {{ box-sizing: border-box; }}
      body {{
        margin: 0;
        font-family: "PingFang SC", "Noto Sans SC", sans-serif;
        color: var(--text);
        background:
          radial-gradient(circle at top left, #fff4d5 0, transparent 28%),
          radial-gradient(circle at top right, #dff1ea 0, transparent 24%),
          linear-gradient(180deg, #faf7f1 0%, var(--bg) 100%);
      }}
      main {{
        width: min(780px, calc(100vw - 28px));
        margin: 0 auto;
        padding: 24px 0 40px;
      }}
      .hero {{
        background: var(--panel);
        border: 1px solid var(--line);
        border-radius: 28px;
        padding: 24px 20px;
        box-shadow: var(--shadow);
      }}
      .hero.compact {{
        padding-bottom: 18px;
      }}
      .hero-list {{
        padding-top: 20px;
        padding-bottom: 20px;
      }}
      .hero h1 {{
        margin: 0;
        font-size: clamp(28px, 6vw, 42px);
        line-height: 1.08;
      }}
      .hero p {{
        margin: 10px 0 0;
        color: var(--muted);
        font-size: 15px;
        line-height: 1.7;
      }}
      .eyebrow {{
        display: inline-flex;
        align-items: center;
        min-height: 30px;
        margin-bottom: 12px;
        padding: 0 12px;
        border-radius: 999px;
        background: var(--accent-soft);
        color: var(--accent);
        font-size: 12px;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
      }}
      .list-section,
      .qr-shell {{
        margin-top: 18px;
      }}
      .section-shell {{
        overflow: hidden;
        border: 1px solid var(--line);
        border-radius: 24px;
        background: var(--panel);
        box-shadow: 0 12px 30px rgba(24, 37, 34, 0.06);
      }}
      .section-title {{
        display: flex;
        align-items: center;
        gap: 10px;
        margin-bottom: 12px;
      }}
      .section-title span {{
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 34px;
        height: 34px;
        border-radius: 999px;
        background: var(--accent-soft);
        color: var(--accent);
        font-weight: 700;
      }}
      .section-title h2 {{
        margin: 0;
        font-size: 18px;
      }}
      .link-list {{
        display: grid;
      }}
      .group-link {{
        display: grid;
        grid-template-columns: auto 1fr auto;
        align-items: center;
        gap: 14px;
        min-height: 78px;
        padding: 14px 16px;
        border-bottom: 1px solid rgba(27, 30, 31, 0.06);
        color: inherit;
        text-decoration: none;
      }}
      .group-link:last-child {{
        border-bottom: 0;
      }}
      .group-link-icon {{
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 42px;
        height: 42px;
        border-radius: 14px;
        background: linear-gradient(180deg, #dcf6e9 0%, #cdeedf 100%);
        color: var(--accent);
        font-size: 13px;
        font-weight: 800;
        letter-spacing: 0.06em;
      }}
      .group-link-copy {{
        display: grid;
        gap: 4px;
        min-width: 0;
      }}
      .group-link-title {{
        font-size: 17px;
        font-weight: 700;
        line-height: 1.45;
      }}
      .group-link-hint {{
        color: var(--muted);
        font-size: 13px;
        line-height: 1.4;
      }}
      .group-link-arrow {{
        color: #a3aba8;
        font-size: 22px;
        line-height: 1;
      }}
      .qr-card {{
        background: var(--panel);
        border: 1px solid var(--line);
        border-radius: 30px;
        padding: 22px 18px 20px;
        box-shadow: var(--shadow);
        text-align: center;
      }}
      .qr-card img {{
        display: block;
        width: min(100%, 420px);
        margin: 0 auto;
        border-radius: 24px;
        background: #ffffff;
      }}
      .qr-card p {{
        margin: 16px 0 0;
        color: var(--muted);
        font-size: 14px;
        line-height: 1.6;
      }}
      .back-link {{
        display: inline-flex;
        margin-bottom: 14px;
        color: var(--accent);
        font-size: 14px;
        font-weight: 700;
        text-decoration: none;
      }}
      .empty {{
        padding: 18px;
        border-radius: 18px;
        background: rgba(255, 255, 255, 0.78);
        border: 1px dashed var(--line);
        color: var(--muted);
      }}
    </style>
  </head>
  <body>
    <main>{body}</main>
  </body>
</html>
""".strip()
