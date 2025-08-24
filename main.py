"""
WebExtractor - main.py

DISCLAIMER:
This software is provided for educational, research, and legitimate business purposes only.
You are solely responsible for ensuring that your use of this software complies with all applicable laws, regulations, and the terms of service of any websites you access or analyze.
The authors and contributors disclaim any liability for misuse or illegal activity.
Do not use this tool to scrape or analyze websites without proper authorization or in violation of copyright or data protection laws.

Flask app entry point, main route management, and module loading.
Modular project, ready for future extensions.
"""

from flask import Flask, render_template, request, redirect, url_for, send_from_directory, jsonify
import os

# Import modules (to be implemented)
from scraper.site_scraper import SiteScraper
from config.config_manager import save_config, load_configs, get_all_labels, get_config_by_label, reset_all_configs
from report.report_generator import generate_report
from report.ai_input_generator import generate_ai_input
from report.site_map_generator import generate_site_map_json, generate_site_map_html
from report.screenshot_generator import generate_screenshots
# from ai import ai_manager

# For OpenAI
import openai

app = Flask(__name__, template_folder="frontend/templates", static_folder="frontend/static")

# Directory where generated projects will be saved
OUTPUT_DIR = os.path.join(os.getcwd(), "output")
os.makedirs(OUTPUT_DIR, exist_ok=True)

@app.route("/", methods=["GET", "POST"])
def index():
    """
    Home page: form for project name, website URL, and configured AI selection.
    """
    ai_labels = get_all_labels()
    if request.method == "POST":
        project_name = request.form.get("project_name")
        site_url = request.form.get("site_url")
        ai_label = request.form.get("ai_label")
        language = request.form.get("language")
        use_dynamic = request.form.get("use_dynamic") == "on"
        # Retrieve the selected AI config
        ai_config = get_config_by_label(ai_label)
        # Pass necessary parameters to the progress bar (add ai_config if needed)
        return redirect(url_for("progress", project=project_name, url=site_url, ai_label=ai_label, language=language, use_dynamic=use_dynamic))
    return render_template("index.html", ai_labels=ai_labels)

@app.route("/config", methods=["GET", "POST"])
def config():
    """
    AI configuration page: select provider, enter API key and model.
    Allows saving multiple AI configurations.
    """
    if request.method == "POST":
        ai_provider = request.form.get("ai_provider")
        api_key = request.form.get("api_key")
        ai_model = request.form.get("ai_model")
        label = f"{ai_provider} - {ai_model}"
        save_config(ai_provider, api_key, ai_model, label)
        return redirect(url_for("config"))
    # Show the list of already configured AIs
    configs = load_configs()
    return render_template("config.html", configs=configs, provider="", api_key="", ai_model="")

@app.route("/progress")
def progress():
    """
    Page with dynamic progress bar.
    """
    project = request.args.get("project")
    url = request.args.get("url")
    ai_label = request.args.get("ai_label")
    language = request.args.get("language", "en")
    use_dynamic = request.args.get("use_dynamic", "False") == "True"
    return render_template("progress.html", project=project, url=url, ai_label=ai_label, language=language, use_dynamic=use_dynamic)

@app.route("/start_scraping", methods=["POST"])
def start_scraping():
    """
    Endpoint called via AJAX to start scraping and report generation.
    """
    try:
        data = request.json
        project = data.get("project")
        url = data.get("url")
        use_dynamic = data.get("use_dynamic", False)
        language = data.get("language", "en")
        # Perform actual scraping
        wait_selector = "#root" if use_dynamic else "body"
        scraper = SiteScraper(url, use_dynamic=use_dynamic, wait_selector=wait_selector)
        pages = scraper.scrape()
        # Generate AI-optimized intermediate file
        ai_input_path = os.path.join(OUTPUT_DIR, project, "ai_input.json")
        os.makedirs(os.path.dirname(ai_input_path), exist_ok=True)
        generate_ai_input(pages, project, ai_input_path)
        # Generate detailed HTML report
        report_path = os.path.join(OUTPUT_DIR, project, "report.html")
        generate_report(pages, project, report_path, language=language)
        # Generate site map (json + html)
        site_map_json_path = os.path.join(OUTPUT_DIR, project, "site_map.json")
        site_map_html_path = os.path.join(OUTPUT_DIR, project, "site_map.html")
        generate_site_map_json(pages, site_map_json_path)
        generate_site_map_html(pages, site_map_html_path)
        # Generate PNG screenshots for each page
        generate_screenshots(pages, os.path.join(OUTPUT_DIR, project))
        from report.screenshot_generator import generate_screenshots_gallery
        generate_screenshots_gallery(os.path.join(OUTPUT_DIR, project))
        return jsonify({
            "status": "done",
            "report_path": report_path,
            "ai_input_path": ai_input_path,
            "site_map_json_path": site_map_json_path,
            "site_map_html_path": site_map_html_path
        })
    except Exception as e:
        import traceback
        print("Error in /start_scraping:", traceback.format_exc())
        return jsonify({"status": "error", "message": str(e)}), 500

import zipfile
import io

@app.route("/download_zip/<project>")
def download_zip(project):
    """
    Download the entire project folder as a ZIP archive.
    """
    project_dir = os.path.join(OUTPUT_DIR, project)
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(project_dir):
            for file in files:
                abs_path = os.path.join(root, file)
                rel_path = os.path.relpath(abs_path, project_dir)
                zipf.write(abs_path, arcname=rel_path)
    zip_buffer.seek(0)
    return send_from_directory(
        directory=os.path.dirname(zip_buffer.name),
        path=os.path.basename(zip_buffer.name),
        as_attachment=True,
        download_name=f"{project}.zip"
    ) if hasattr(zip_buffer, "name") else (
        # Fallback for BytesIO without .name
        (lambda: (
            zip_buffer.seek(0),
            app.response_class(
                zip_buffer.read(),
                mimetype="application/zip",
                headers={"Content-Disposition": f"attachment; filename={project}.zip"}
            )
        ))()[1]
    )

@app.route("/download/<project>")
def download(project):
    """
    Download the project folder (report and data).
    """
    project_dir = os.path.join(OUTPUT_DIR, project)
    # In the future: zip the folder, for now only report.html
    return send_from_directory(project_dir, "report.html", as_attachment=True)

@app.route("/view_report/<project>")
def view_report(project):
    """
    View the technical report (report.html) of the project.
    """
    project_dir = os.path.join(OUTPUT_DIR, project)
    return send_from_directory(project_dir, "report.html", as_attachment=False)

@app.route("/view_ai_input/<project>")
def view_ai_input(project):
    """
    View the ai_input.json file of the project.
    """
    project_dir = os.path.join(OUTPUT_DIR, project)
    return send_from_directory(project_dir, "ai_input.json", as_attachment=False, mimetype="application/json")

@app.route("/view_screenshot/<project>/<filename>")
def view_screenshot(project, filename):
    """
    View a single PNG screenshot of the project.
    """
    project_dir = os.path.join(OUTPUT_DIR, project, "screenshots")
    return send_from_directory(project_dir, filename, as_attachment=False, mimetype="image/png")

@app.route("/view_screenshots/<project>")
def view_screenshots(project):
    """
    View the screenshots.html gallery of the project.
    """
    project_dir = os.path.join(OUTPUT_DIR, project)
    return send_from_directory(project_dir, "screenshots.html", as_attachment=False)

@app.route("/download_site_map/<project>")
def download_site_map(project):
    """
    Download/view the graphical site map (site_map.html) of the project.
    """
    project_dir = os.path.join(OUTPUT_DIR, project)
    return send_from_directory(project_dir, "site_map.html", as_attachment=False)

@app.route("/download_user_report/<project>")
def download_user_report(project):
    """
    Download the user-friendly report generated by AI.
    """
    project_dir = os.path.join(OUTPUT_DIR, project)
    return send_from_directory(project_dir, "report_user.html", as_attachment=True)

@app.route("/get_models", methods=["POST"])
def get_models():
    """
    Returns the list of available models for the selected AI provider.
    """
    data = request.get_json()
    provider = data.get("provider")
    api_key = data.get("api_key")
    models = []
    try:
        if provider == "openai":
            openai.api_key = api_key
            all_models = openai.models.list()
            for m in all_models.data:
                if any(x in m.id for x in ["gpt", "davinci", "curie", "babbage", "ada"]):
                    models.append({"id": m.id, "name": m.id})
            if not models:
                return jsonify({"success": False, "error": "No valid model found"})
            return jsonify({"success": True, "models": models})
        elif provider == "anthropic":
            # In the future: key validation via API, for now manually updated list
            models = [
                {"id": "claude-3-opus-20240229", "name": "Claude 3 Opus"},
                {"id": "claude-3-sonnet-20240229", "name": "Claude 3 Sonnet"},
                {"id": "claude-3-haiku-20240307", "name": "Claude 3 Haiku"},
                {"id": "claude-2.1", "name": "Claude 2.1"},
            ]
            return jsonify({"success": True, "models": models})
        elif provider == "gemini":
            # In the future: key validation via API, for now manually updated list
            models = [
                {"id": "gemini-1.5-pro-latest", "name": "Gemini 1.5 Pro"},
                {"id": "gemini-1.0-pro", "name": "Gemini 1.0 Pro"},
                {"id": "gemini-pro-vision", "name": "Gemini Pro Vision"},
            ]
            return jsonify({"success": True, "models": models})
        elif provider == "deepseek":
            # Deepseek API is OpenAI-compatible, but no official SDK: manually updated list
            models = [
                {"id": "deepseek-chat", "name": "Deepseek Chat"},
                {"id": "deepseek-coder", "name": "Deepseek Coder"},
                {"id": "deepseek-llm", "name": "Deepseek LLM"},
            ]
            return jsonify({"success": True, "models": models})
        else:
            return jsonify({"success": False, "error": "Provider not supported"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

@app.route("/generate_user_report", methods=["POST"])
def generate_user_report_route():
    """
    Generates the user-friendly report via AI and returns the file path.
    """
    data = request.json
    project = data.get("project")
    ai_label = data.get("ai_label")
    language = data.get("language", "it")
    ai_config = get_config_by_label(ai_label)
    ai_input_path = os.path.join(OUTPUT_DIR, project, "ai_input.json")
    user_report_path = os.path.join(OUTPUT_DIR, project, "report_user.html")
    from ai.ai_manager import generate_user_report
    generate_user_report(ai_config, ai_input_path, user_report_path, language=language)
    return jsonify({"status": "done", "user_report_path": user_report_path})

@app.route("/history")
def history():
    """
    List of previously generated projects, with download and regenerate options.
    """
    output_dir = OUTPUT_DIR
    generations = []
    import datetime
    import json
    for folder in os.listdir(output_dir):
        folder_path = os.path.join(output_dir, folder)
        if not os.path.isdir(folder_path):
            continue
        # Get the last modified date/time (most recent file in the folder)
        last_mod = 0
        for root, dirs, files in os.walk(folder_path):
            for f in files:
                fp = os.path.join(root, f)
                try:
                    mtime = os.path.getmtime(fp)
                    if mtime > last_mod:
                        last_mod = mtime
                except Exception:
                    pass
        date_str = datetime.datetime.fromtimestamp(last_mod).strftime("%Y-%m-%d %H:%M") if last_mod else ""
        files = os.listdir(folder_path)
        # Get site_url from ai_input.json if it exists
        site_url = None
        ai_input_path = os.path.join(folder_path, "ai_input.json")
        if os.path.exists(ai_input_path):
            try:
                with open(ai_input_path, "r") as f:
                    data = json.load(f)
                    if "pages" in data and data["pages"]:
                        site_url = data["pages"][0].get("url")
            except Exception:
                pass
        generations.append({
            "folder": folder,
            "project": folder,
            "date": date_str,
            "has_report": "report.html" in files,
            "has_user_report": "report_user.html" in files,
            "has_ai_input": "ai_input.json" in files,
            "has_site_map_json": "site_map.json" in files,
            "has_site_map_html": "site_map.html" in files,
            "has_screenshots": "screenshots" in files and any(f.endswith(".png") for f in os.listdir(os.path.join(folder_path, "screenshots"))) if "screenshots" in files else False,
            "site_url": site_url
        })
    generations.sort(key=lambda x: x["date"], reverse=True)
    return render_template("history.html", generations=generations)

import shutil

@app.route("/delete_project/<project>", methods=["POST"])
def delete_project(project):
    """
    Deletes the entire project folder from output/.
    """
    project_dir = os.path.join(OUTPUT_DIR, project)
    try:
        if os.path.isdir(project_dir):
            shutil.rmtree(project_dir)
            return jsonify({"success": True, "message": f"Project '{project}' deleted."})
        else:
            return jsonify({"success": False, "message": "Project folder not found."}), 404
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@app.route("/reset_api_keys", methods=["POST"])
def reset_api_keys():
    """
    Reset (delete) all saved API keys/configurations.
    """
    try:
        reset_all_configs()
        return jsonify({"success": True, "message": "All API keys have been reset."})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

if __name__ == "__main__":
    app.run(debug=True)
