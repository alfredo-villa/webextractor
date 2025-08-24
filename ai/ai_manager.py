import json
import os
from config.translations import translations
import openai

def generate_user_report(ai_config, ai_input_path, output_path, language="it"):
    """
    Genera un report user-friendly usando l'AI selezionata.
    - ai_config: dict con provider, api_key, ai_model, label
    - ai_input_path: path al file JSON ottimizzato per AI
    - output_path: path dove salvare il report HTML generato
    - language: codice lingua (it, en, es, fr, de)
    """
    t = translations.get(language, translations["en"])
    provider = ai_config["provider"]
    api_key = ai_config["api_key"]
    ai_model = ai_config["ai_model"]

    with open(ai_input_path, "r", encoding="utf-8") as f:
        ai_data = json.load(f)

    project = ai_data.get("project", "")
    pages = ai_data.get("pages", [])

    prompt_template = t["ai_prompt"]
    system_prompt = t["ai_system"]

    results = []
    for idx, page in enumerate(pages):
        # Prepara il prompt ottimizzato
        page_data = json.dumps(page, ensure_ascii=False, indent=2)
        prompt = prompt_template.format(page_data=page_data)

        if provider == "openai":
            openai.api_key = api_key
            response = openai.chat.completions.create(
                model=ai_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.4,
                max_tokens=1024
            )
            summary = response.choices[0].message.content.strip()
        else:
            summary = f"[Provider {provider} non ancora implementato]"

        results.append({
            "url": page.get("url", ""),
            "title": page.get("title", ""),
            "summary": summary
        })

    def format_ai_text(text):
        import re
        # Titoli tra ** ** → <b>...</b><br>
        text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b><br>", text)
        # Doppio newline → <br><br>
        text = re.sub(r"\n{2,}", "<br><br>", text)
        # Singolo newline → <br>
        text = re.sub(r"(?<!<br>)\n", "<br>", text)
        return text

    # Genera report HTML user-friendly
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(f"""<!DOCTYPE html>
<html lang="{language}">
<head>
    <meta charset="utf-8">
    <title>{t['user_report_title'].format(project_name=project)}</title>
    <style>
        body {{ font-family: Arial, sans-serif; background: #f8f9fa; color: #222; }}
        h1, h2 {{ color: #0d6efd; }}
        .page-section {{ margin-bottom: 50px; border-bottom: 1px solid #eee; padding-bottom: 20px; }}
        .url-title {{ font-size: 1.1em; color: #333; }}
        .summary {{ margin-top: 10px; font-size: 1.08em; }}
        .anchor-nav {{ margin-bottom: 30px; }}
        .anchor-nav a {{ margin-right: 18px; color: #0d6efd; text-decoration: none; }}
        .anchor-nav a:hover {{ text-decoration: underline; }}
    </style>
</head>
<body>
    <h1>{t['user_report_title'].format(project_name=project)}</h1>
    <div class="anchor-nav">
        <b>{t['index']}</b>
        {"".join([f'<a href="#page{idx}">{r["title"] or r["url"]}</a>' for idx, r in enumerate(results)])}
    </div>
""")
        for idx, r in enumerate(results):
            f.write(f'<div class="page-section" id="page{idx}">')
            f.write(f'<h2>{r["title"] or r["url"]}</h2>')
            f.write(f'<div class="url-title"><b>{t["url"]}:</b> <a href="{r["url"]}" target="_blank">{r["url"]}</a></div>')
            f.write(f'<div class="summary">{format_ai_text(r["summary"])}</div>')
            f.write('</div>')
        f.write("</body></html>")
