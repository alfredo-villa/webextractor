import os
import json
from urllib.parse import urlparse

def build_site_tree(pages):
    """
    Costruisce una struttura ad albero della site map a partire dalla lista delle pagine.
    Ogni nodo ha: url, title, children.
    """
    # Mappa url -> nodo
    url_to_node = {}
    for page in pages:
        url_to_node[page["url"]] = {
            "url": page["url"],
            "title": page.get("title") or page["url"],
            "children": [],
            "links": [l["href"] for l in page.get("links", []) if l["type"] == "internal"]
        }

    # Trova la root (la pagina con meno path, tipicamente la home)
    def url_depth(url):
        parsed = urlparse(url)
        return len(parsed.path.strip("/").split("/")) if parsed.path.strip("/") else 0

    root_url = min(url_to_node.keys(), key=url_depth)
    visited = set()

    def build_node(url):
        if url in visited or url not in url_to_node:
            return None
        visited.add(url)
        node = url_to_node[url]
        # Aggiungi figli solo se non già visitati
        children = []
        for link in node["links"]:
            child = build_node(link)
            if child:
                children.append(child)
        node["children"] = children
        return {
            "url": node["url"],
            "title": node["title"],
            "children": node["children"]
        }

    tree = build_node(root_url)
    return tree

def generate_site_map_json(pages, output_path):
    """
    Genera la site map gerarchica in formato JSON.
    """
    tree = build_site_tree(pages)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(tree, f, ensure_ascii=False, indent=2)

def generate_site_map_html(pages, output_path):
    """
    Genera una visualizzazione grafica della site map in HTML (ad albero interattivo).
    """
    tree = build_site_tree(pages)
    def render_node(node):
        if not node["children"]:
            return f'<li><a href="{node["url"]}" target="_blank">{node["title"]}</a></li>'
        else:
            return f'<li><a href="{node["url"]}" target="_blank">{node["title"]}</a><ul>{"".join([render_node(child) for child in node["children"]])}</ul></li>'

    html_tree = f'<ul>{render_node(tree)}</ul>' if tree else "<p>Nessuna struttura trovata.</p>"

    html = f"""<!DOCTYPE html>
<html lang="it">
<head>
    <meta charset="utf-8">
    <title>Site Map Gerarchica</title>
    <style>
        body {{ font-family: Arial, sans-serif; background: #f8f9fa; color: #222; }}
        h1 {{ color: #0d6efd; }}
        ul {{ list-style-type: none; }}
        li {{ margin: 6px 0; }}
        li > ul {{ margin-left: 24px; border-left: 2px solid #eee; padding-left: 12px; }}
        a {{ color: #0d6efd; text-decoration: none; }}
        a:hover {{ text-decoration: underline; }}
    </style>
</head>
<body>
    <h1>Site Map Gerarchica</h1>
    <div>
        {html_tree}
    </div>
</body>
</html>
"""
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)
