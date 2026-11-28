from flask import Flask, Response, jsonify, render_template, request

from database.db import (
    SAMPLE_EXAM_NOTES,
    init_db,
    load_latest_study_set,
    save_quiz_attempt,
    save_study_set,
)
from services.exporter import build_offline_study_pack_html
from services.file_parsers import extract_text_from_file
from services.nlp_engine import ExamPriorityEngine

app = Flask(__name__)
init_db()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/sample-notes", methods=["GET"])
def api_sample_notes():
    return jsonify({"notes": SAMPLE_EXAM_NOTES})


@app.route("/api/latest", methods=["GET"])
def api_latest():
    latest = load_latest_study_set()
    if not latest:
        return jsonify({"study_set_id": None, "quiz": [], "flashcards": []})
    return jsonify(latest)


@app.route("/api/generate", methods=["POST"])
def api_generate():
    data = request.get_json(silent=True) or {}
    notes = (data.get("notes") or "").strip()
    min_items = int(data.get("min_items") or 20)
    source_filename = data.get("source_filename")

    if len(notes) < 40:
        return (
            jsonify(
                {
                    "error": "Please paste study notes, import a file, or click 'Load Sample Exam Notes' first."
                }
            ),
            400,
        )

    engine = ExamPriorityEngine(notes)
    result = engine.generate(min_items=min_items)

    if not result["quiz"] and not result["flashcards"]:
        return (
            jsonify(
                {
                    "error": "Could not extract structured exam facts. Add complete sentences or 'Term: Definition' lines."
                }
            ),
            400,
        )

    study_set_id = save_study_set(
        raw_notes=notes,
        quiz=result["quiz"],
        flashcards=result["flashcards"],
        min_items=min_items,
        source_filename=source_filename,
    )

    return jsonify(
        {
            "study_set_id": study_set_id,
            "quiz": result["quiz"],
            "flashcards": result["flashcards"],
            "warning": result["warning"],
        }
    )


@app.route("/api/import-file", methods=["POST"])
def api_import_file():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded."}), 400

    uploaded = request.files["file"]
    if not uploaded or not uploaded.filename:
        return jsonify({"error": "Empty filename."}), 400

    try:
        raw_bytes = uploaded.read()
        extracted_text = extract_text_from_file(uploaded.filename, raw_bytes)
        if not extracted_text:
            return jsonify({"error": "No readable text could be extracted from this file."}), 400
        return jsonify({"filename": uploaded.filename, "text": extracted_text})
    except ValueError as err:
        return jsonify({"error": str(err)}), 400
    except Exception as err:
        return jsonify({"error": f"Could not read file: {err}"}), 500


@app.route("/api/attempts", methods=["POST"])
def api_save_attempt():
    data = request.get_json(silent=True) or {}
    attempt_id = save_quiz_attempt(
        study_set_id=data.get("study_set_id"),
        score=int(data.get("score") or 0),
        total=int(data.get("total") or 0),
        percentage=int(data.get("percentage") or 0),
    )
    return jsonify({"attempt_id": attempt_id, "status": "saved"})


@app.route("/api/export", methods=["POST"])
def api_export():
    data = request.get_json(silent=True) or {}
    quiz = data.get("quiz") or []
    flashcards = data.get("flashcards") or []
    html_content = build_offline_study_pack_html(quiz, flashcards)
    return Response(
        html_content,
        mimetype="text/html; charset=utf-8",
        headers={
            "Content-Disposition": 'attachment; filename="StudEasy_Offline_StudyPack.html"'
        },
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
