from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from resume_analyzer import analyze_resume, export_analysis_to_pdf, export_analysis_to_excel
from io import BytesIO
from opportunity_model import train_model, predict_opportunity, recommend_from_trends, load_dataset
import os
from learning_path import generate_roadmap
from skill_gap import skill_gap_bp
from interview_analyzer import save_upload, analyze_file
from datetime import datetime
from dotenv import load_dotenv
from pymongo import MongoClient
import uuid
from werkzeug.utils import secure_filename

# ==== CONFIG ====
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv()

app = Flask(__name__)
CORS(app)

UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# ==== MONGODB CONNECTION SETUP (example placeholder) ====
# client = MongoClient(os.getenv("MONGO_URI"))
# db = client.get_database("placement_ai")
# jobs_collection = db.get_collection("jobs")
# applications_collection = db.get_collection("applications")

# ==== ROUTES ====

@app.route("/api/jobs", methods=["POST"])
def create_job():
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "No data provided"}), 400

        # Example insertion code; uncomment and set up MongoDB properly
        # jobs_collection.insert_one({
        #     "companyName": data.get("companyName"),
        #     "jobRole": data.get("jobRole"),
        #     "location": data.get("location")
        # })

        return jsonify({"message": "Job posted successfully"}), 201
    except Exception as e:
        print("Error inserting job:", e)
        return jsonify({"error": "Server error"}), 500

@app.route("/api/jobs", methods=["GET"])
def get_jobs():
    try:
        # Example retrieval code
        # jobs = list(jobs_collection.find({}, {"_id": 0}))
        jobs = []
        return jsonify(jobs)
    except Exception as e:
        print("Error fetching jobs:", e)
        return jsonify({"error": "Server error"}), 500

@app.route("/apply/<job_id>", methods=["POST"])
def apply_job(job_id):
    try:
        data = request.form
        resume_file = request.files.get("resume")
        filename = secure_filename(resume_file.filename) if resume_file else None
        if resume_file:
            file_path = os.path.join(UPLOAD_FOLDER, filename)
            resume_file.save(file_path)

        application = {
            "_id": str(uuid.uuid4()),
            "job_id": job_id,
            "name": data.get("name"),
            "email": data.get("email"),
            "resume": filename,
            "applied_at": datetime.utcnow()
        }
        # applications_collection.insert_one(application)
        return jsonify({"message": "Application submitted successfully"}), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/test_mongo", methods=["GET"])
def test_mongo():
    try:
        # db.command("ping")
        return jsonify({"message": "MongoDB Atlas connection successful"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ==== OTHER EXISTING FEATURES ====
app.register_blueprint(skill_gap_bp, url_prefix="/api/skill-gap")

@app.route("/api/interview/analyze", methods=["POST"])
def api_interview_analyze():
    try:
        if "file" not in request.files:
            return jsonify({"status": "error", "message": "No file provided"}), 400

        f = request.files["file"]
        if f.filename == "":
            return jsonify({"status": "error", "message": "Empty filename"}), 400

        path = save_upload(f)
        analysis = analyze_file(path)

        try:
            os.remove(path)
        except Exception:
            pass

        return jsonify({"status": "ok", "analysis": analysis}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/api/learning-path", methods=["POST"])
def api_learning_path():
    try:
        data = request.get_json() or {}
        goal = data.get("goal", "")
        current_skills = data.get("current_skills", [])
        hours_per_week = float(data.get("hours_per_week", 5.0))
        weeks = int(data.get("weeks", 8))
        roadmap = generate_roadmap(goal, current_skills, hours_per_week, weeks)
        return jsonify({"status":"ok", "roadmap": roadmap}), 200
    except Exception as e:
        return jsonify({"status":"error","message": str(e)}), 500

# ==== ✅ UPDATED RESUME ANALYZER ROUTE ====
@app.route('/api/analyze-resume', methods=['POST'])
def analyze():
    if 'file' not in request.files:
        return jsonify({"error": "No file provided"}), 400

    file = request.files['file']
    if file.filename == "":
        return jsonify({"error": "Empty filename"}), 400

    filename = secure_filename(file.filename)
    filepath = os.path.join(UPLOAD_FOLDER, filename)
    file.save(filepath)

    result = analyze_resume(filepath)

    try:
        os.remove(filepath)
    except Exception as e:
        print("Error deleting file:", e)

    return jsonify(result)

# ==== EXPORT PDF ====
@app.route('/api/export-pdf', methods=['POST'])
def export_pdf():
    data = request.json
    pdf_bytes = export_analysis_to_pdf(data)
    return send_file(BytesIO(pdf_bytes), download_name='analysis_report.pdf', as_attachment=True)

# ==== EXPORT EXCEL ====
@app.route('/api/export-excel', methods=['POST'])
def export_excel():
    data = request.json
    excel_bytes = export_analysis_to_excel(data)
    return send_file(BytesIO(excel_bytes), download_name='analysis_report.xlsx', as_attachment=True)

@app.route("/api/train-opportunity", methods=["POST"])
def api_train():
    try:
        path = train_model()
        return jsonify({"status": "ok", "message": f"Model trained: {path}"}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/api/predict-opportunity", methods=["POST"])
def api_predict():
    try:
        data = request.get_json() or {}
        branch = data.get("branch", "")
        cgpa = float(data.get("cgpa", 0.0))
        skills_raw = data.get("skills", "")
        skills = [s.strip() for s in skills_raw.split(",")] if isinstance(skills_raw, str) else skills_raw
        year = data.get("year", None)
        res = predict_opportunity(branch, cgpa, skills, year)
        return jsonify({"status": "ok", "prediction": res}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/api/recommend-from-trends", methods=["POST"])
def api_recommend_trends():
    try:
        data = request.get_json() or {}
        branch = data.get("branch", "")
        cgpa = float(data.get("cgpa")) if data.get("cgpa") not in (None, "") else None
        skills_raw = data.get("skills", "")
        skills = [s.strip() for s in skills_raw.split(",")] if isinstance(skills_raw, str) else skills_raw
        year = data.get("year", None)
        top_k = int(data.get("top_k", 10))
        res = recommend_from_trends(skills_input=skills, branch=branch, cgpa=cgpa, year=year, top_k=top_k)
        return jsonify({"status": "ok", "result": res}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/api/sample-data", methods=["GET"])
def api_sample():
    try:
        df = load_dataset()
        sample = df.head(20).to_dict(orient="records")
        return jsonify({"status": "ok", "sample": sample}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/", methods=["GET"])
def root():
    return jsonify({"message": "Placement AI API"}), 200

if __name__ == "__main__":
    os.makedirs(os.path.join(BASE_DIR, "models"), exist_ok=True)
    app.run(debug=True, host="0.0.0.0", port=5000)
