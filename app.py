# =============== Commented code is for offline model =================
import os

# os.environ["HF_HUB_OFFLINE"] = "1"
# os.environ["TRANSFORMERS_OFFLINE"] = "1"

from flask import Flask, render_template, request, url_for, send_from_directory, abort, redirect, session
from pathlib import Path
import time
from modules.transcriber import audio_to_text
from modules.mom_generator import generate_mom
from modules.validator import validate_mom
from modules.doc_generator import generate_docx
# import modules.model_check
if not os.getenv("GROQ_API_KEY"):
    import modules.model_check

app = Flask(__name__)

# REQUIRED FOR PRG RELOAD SECURITY: Configures application cookie signing signature
app.secret_key = "secure_meetingmind_session_key_2026"

# -----------------------------
# Folders (FIXED: Using absolute path resolution from script root)
# -----------------------------
BASE_DIR = Path(__file__).resolve().parent
UPLOAD_FOLDER = BASE_DIR / "uploads"
OUTPUT_TRANSCRIPTS_DIR = BASE_DIR / "outputs" / "transcripts"
OUTPUT_MOMS_DIR = BASE_DIR / "outputs" / "moms"

UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
OUTPUT_TRANSCRIPTS_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_MOMS_DIR.mkdir(parents=True, exist_ok=True)


# -----------------------------
# Save helper
# -----------------------------
def save_file(content: str, output_dir: Path, prefix: str) -> str:
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    filename = f"{prefix}_{timestamp}.txt"
    file_path = output_dir / filename

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)

    return str(file_path)


# -----------------------------
# Process MoM
# -----------------------------
def generate_meeting_mom(transcript: str):
    mom = generate_mom(transcript)

    mom = validate_mom(transcript, mom)

    txt_path = save_file(mom, OUTPUT_MOMS_DIR, "mom")

    docx_path = generate_docx(mom, str(OUTPUT_MOMS_DIR), "mom")

    return mom, txt_path, docx_path


# -----------------------------
# Home
# -----------------------------
@app.route("/")
def index():
    # Clear out all previous session variables to ensure a fresh upload pipeline
    session.pop("processed_meeting_mind_data", None)
    session.pop("allow_result_access", None)
    session.clear() 
    
    return render_template("index.html")


# -----------------------------
# Process route (RELOAD SECURE VIA REDIRECT)
# -----------------------------
@app.route("/process", methods=["POST"])
def process():
    start_time = time.time()

    if "file" not in request.files:
        return "No file uploaded", 400

    file = request.files["file"]

    if file.filename == "":
        return "No file selected", 400

    file_path = UPLOAD_FOLDER / file.filename

    # FILE SAVE
    with open(file_path, "wb") as f:
        f.write(file.read())

    ext = file_path.suffix.lower()

    # Initialize variables
    transcript = ""
    transcript_data = {}
    t_txt = None
    t_docx = None

    # -----------------------------
    # ROUTE FLOW 1: RAW TEXT FILE PROCESSING
    # -----------------------------
    if ext == ".txt":
        file_type = "TEXT 📄"
        
        with open(file_path, "r", encoding="utf-8") as f:
            transcript = f.read()

        transcript_data = {
            "language": "Text Document",
            "duration": "N/A",
        }

        t_txt = str(file_path)
        absolute_t_docx = generate_docx(transcript, str(OUTPUT_TRANSCRIPTS_DIR), "transcript")
        t_docx = absolute_t_docx

    # -----------------------------
    # ROUTE FLOW 2: AUDIO RECORDINGS MANIFEST
    # -----------------------------
    else:
        file_type = "AUDIO 🎧"
        
        result = audio_to_text(str(file_path))
        transcript = result["english_transcript"]

        transcript_data = {
            "language": result.get("language", "English"),
            "duration": result.get("duration", 0)
        }

        t_txt = save_file(transcript, OUTPUT_TRANSCRIPTS_DIR, "transcript")
        absolute_t_docx = generate_docx(transcript, str(OUTPUT_TRANSCRIPTS_DIR), "transcript")
        t_docx = absolute_t_docx

    # -----------------------------
    # STEP 2: MoM GENERATION
    # -----------------------------
    mom, m_txt, m_docx = generate_meeting_mom(transcript)

    # Clean file extraction tags
    t_txt_name = os.path.basename(t_txt) if t_txt else None
    t_docx_name = os.path.basename(t_docx) if t_docx else None
    m_txt_name = os.path.basename(m_txt) if m_txt else None
    m_docx_name = os.path.basename(m_docx) if m_docx else None

    elapsed = round(time.time() - start_time, 2)

    # STASH PROCESSED DATA SECURELY INSIDE CLIENT COOKIE SESSION
    session["processed_meeting_mind_data"] = {
        "language": transcript_data.get("language", "unknown"),
        "duration": transcript_data.get("duration", 0),
        "transcript": transcript,
        "mom": mom,
        "t_txt_name": t_txt_name,
        "t_docx_name": t_docx_name,
        "m_txt_name": m_txt_name,
        "m_docx_name": m_docx_name,
        "time_taken": elapsed,
        "file_type": file_type
    }

    session["allow_result_access"] = True

    # Redirect client away from the form handling POST endpoint natively
    return redirect(url_for("result_page"))


# -----------------------------
# Clean GET view path (Safe from browser refreshes)
# -----------------------------
@app.route("/result")
def result_page():
    # SECURITY GATE: If the token is missing or False, block the user instantly
    if not session.get("allow_result_access") or "processed_meeting_mind_data" not in session:
        # Clear any stale data remnants and redirect home
        session.pop("processed_meeting_mind_data", None)
        session.pop("allow_result_access", None)
        return redirect(url_for("index"))
        
    data = session["processed_meeting_mind_data"]

    # CONSUME THE TOKEN: Set it to False immediately so the next reload or manual URL entry fails
    session["allow_result_access"] = False

    return render_template(
        "result.html",
        language=data["language"],
        duration=data["duration"],
        transcript=data["transcript"],
        mom=data["mom"],
        transcript_txt=url_for('download_transcript', filename=data["t_txt_name"]) if data["t_txt_name"] else "#",
        transcript_docx=url_for('download_transcript', filename=data["t_docx_name"]) if data["t_docx_name"] else "#",
        mom_txt=url_for('download_mom', filename=data["m_txt_name"]) if data["m_txt_name"] else "#",
        mom_docx=url_for('download_mom', filename=data["m_docx_name"]) if data["m_docx_name"] else "#",
        time_taken=data["time_taken"],
        file_type=data["file_type"]
    )


# -----------------------------
# Route to safely serve Transcripts Folder
# -----------------------------
@app.route("/download-transcript/<filename>")
def download_transcript(filename):
    try:
        return send_from_directory(
            OUTPUT_TRANSCRIPTS_DIR.resolve(), 
            filename, 
            as_attachment=True
        )
    except FileNotFoundError:
        abort(404)


# -----------------------------
# Route to safely serve Minutes (MoM) Folder
# -----------------------------
@app.route("/download-mom/<filename>")
def download_mom(filename):
    try:
        return send_from_directory(
            OUTPUT_MOMS_DIR.resolve(), 
            filename, 
            as_attachment=True
        )
    except FileNotFoundError:
        abort(404)


# -----------------------------
# Run
# -----------------------------
if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)