import os
from config.translations import translations

def generate_report(pages, project_name, output_path, language="en"):
    """
    Generate a single HTML report, with a section/tab for each URL.
    Each page has a table with: Section, Content, Notes/Observations.
    """
    t = translations.get(language, translations["en"])
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(f"""<!DOCTYPE html>
<html lang="{language}">
<head>
    <meta charset="utf-8">
    <title>{t['report_title'].format(project_name=project_name)}</title>
    <style>
        body {{ font-family: Arial, sans-serif; background: #f8f9fa; color: #222; }}
        h1, h2, h3 {{ color: #0d6efd; }}
        .page-section {{ margin-bottom: 60px; border-bottom: 2px solid #eee; padding-bottom: 30px; }}
        table {{ border-collapse: collapse; width: 100%; margin-top: 10px; background: #fff; }}
        th, td {{ border: 1px solid #ccc; padding: 6px 10px; text-align: left; vertical-align: top; }}
        th {{ background: #e9ecef; }}
        .meta, .seo, .links, .images, .structured {{ font-size: 0.95em; margin-top: 10px; }}
        .anchor-nav {{ margin-bottom: 30px; }}
        .anchor-nav a {{ margin-right: 18px; color: #0d6efd; text-decoration: none; }}
        .anchor-nav a:hover {{ text-decoration: underline; }}
        .url-title {{ font-size: 1.1em; color: #333; }}
        .note {{ color: #888; font-size: 0.95em; }}
        .block-h1 {{ font-weight: bold; color: #0d6efd; }}
        .block-h2 {{ font-weight: bold; color: #198754; }}
        .block-h3 {{ font-weight: bold; color: #fd7e14; }}
    </style>
</head>
<body>
    <h1>{t['report_title'].format(project_name=project_name)}</h1>
    <div class="anchor-nav">
        <b>{t['index']}</b>
        {"".join([f'<a href="#page{idx}">{p["title"] or p["url"]}</a>' for idx, p in enumerate(pages)])}
    </div>
""")
        for idx, page in enumerate(pages):
            f.write(f'<div class="page-section" id="page{idx}">')
            f.write(f'<h2>{page["title"] or page["url"]}</h2>')
            f.write(f'<div class="url-title"><b>{t["url"]}:</b> <a href="{page["url"]}" target="_blank">{page["url"]}</a></div>')

            # SEO/meta
            f.write(f'<div class="seo"><b>{t["seo_meta"]}:</b><ul>')
            meta = page.get("meta", {})
            for k in ["title", "description", "keywords", "og:title", "og:description", "og:image", "twitter:title", "twitter:description", "twitter:image"]:
                if meta.get(k):
                    f.write(f'<li><b>{k}:</b> {meta[k]}</li>')
            f.write('</ul></div>')

            # Heading structure
            if page.get("headings"):
                f.write(f'<div class="meta"><b>{t["heading_structure"]}:</b> ')
                for h in page["headings"]:
                    level, text = h
                    css = f"block-{level.lower()}" if level.lower() in ["h1", "h2", "h3"] else ""
                    f.write(f'<span class="{css}">{level}: {text}</span> &nbsp; ')
                f.write('</div>')

            # Content table
            f.write(f'<table><thead><tr><th>{t["section"]}</th><th>{t["content"]}</th><th>{t["notes"]}</th></tr></thead><tbody>')
            for block in page.get("content_blocks", []):
                # Accept both English and legacy Italian keys for backward compatibility
                section = block.get("section") or block.get("sezione", "")
                content = block.get("content") or block.get("contenuto", "")
                note = block.get("note") or block.get("note/observations") or block.get("note/osservazioni") or block.get("note", "")
                f.write(f'<tr><td>{section}</td><td>{content}</td><td class="note">{note}</td></tr>')
            f.write('</tbody></table>')

            # Links
            if page.get("links"):
                f.write(f'<div class="links"><b>{t["links"]}:</b><ul>')
                for l in page["links"]:
                    f.write(f'<li>[{l["type"]}] <a href="{l["href"]}" target="_blank">{l["text"] or l["href"]}</a></li>')
                f.write('</ul></div>')

            # Images
            if page.get("images"):
                f.write(f'<div class="images"><b>{t["images"]}:</b><ul>')
                for img in page["images"]:
                    f.write(f'<li>src: {img["src"]} | alt: {img["alt"]} | title: {img["title"]}</li>')
                f.write('</ul></div>')

            # Structured data
            if page.get("structured_data"):
                f.write(f'<div class="structured"><b>{t["structured_data"]}:</b><ul>')
                for sd in page["structured_data"]:
                    f.write(f'<li>Type: {sd.get("type", "")} {sd.get("itemtype", "")}<br><pre style="white-space:pre-wrap">{sd["content"]}</pre></li>')
                f.write('</ul></div>')

            f.write('</div>')  # end page-section

        f.write("</body></html>")
