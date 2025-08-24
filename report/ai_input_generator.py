import json

def generate_ai_input(pages, project_name, output_path):
    """
    Genera un file JSON ottimizzato per AI, con i dati essenziali e annotati per ogni pagina.
    """
    ai_data = []
    for page in pages:
        entry = {
            "url": page.get("url", ""),
            "title": page.get("title", ""),
            "meta_description": page.get("meta", {}).get("description", ""),
            "main_headings": [h[1] for h in page.get("headings", []) if h[0] in ("H1", "H2")],
            "call_to_action": [
                block["contenuto"] for block in page.get("content_blocks", [])
                if block["sezione"] in ["button", "link"] and "call" in block["contenuto"].lower()
            ],
            "main_text": " ".join([
                block["contenuto"] for block in page.get("content_blocks", [])
                if block["sezione"] in ["p", "li"] and len(block["contenuto"]) > 30
            ]),
            "key_links": [
                {"text": l["text"], "href": l["href"]}
                for l in page.get("links", []) if l["type"] == "internal"
            ],
            "notes": [
                block for block in page.get("content_blocks", [])
                if block["note"]
            ]
        }
        ai_data.append(entry)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump({
            "project": project_name,
            "pages": ai_data
        }, f, indent=2, ensure_ascii=False)
