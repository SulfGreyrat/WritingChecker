import os
import json
import re
import base64
import threading
import datetime
from flask import Flask, render_template, request, jsonify, send_file
import urllib.request
from docx import Document
from openpyxl import load_workbook
from openpyxl.styles import PatternFill

# ---- Resolve absolute paths relative to THIS script ----
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR   = os.path.join(BASE_DIR, "uploads")
OUTPUT_DIR   = os.path.join(BASE_DIR, "outputs")
HISTORY_FILE = os.path.join(BASE_DIR, "grading_history.json")
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")

# Ensure templates directory exists in current directory
if not os.path.isdir(TEMPLATES_DIR):
    os.makedirs(TEMPLATES_DIR, exist_ok=True)

for d in [UPLOAD_DIR, OUTPUT_DIR]:
    os.makedirs(d, exist_ok=True)

app = Flask(__name__, template_folder=TEMPLATES_DIR)
app.config['UPLOAD_FOLDER'] = UPLOAD_DIR
app.config['OUTPUT_FOLDER'] = OUTPUT_DIR
app.secret_key = 'ielts-grader-secret'

progress_state = {
    "running": False, "total": 0, "done": 0,
    "current": "", "current_phase": "", "results": [], "error": None
}

LM_STUDIO_URL = "http://localhost:1234"
LM_TIMEOUT = 180

# ========== History ==========

def load_history() -> list:
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return []
    return []

def save_session_to_history(session: dict):
    history = load_history()
    history.insert(0, session)
    history = history[:50]
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)

# ========== LM Studio ==========

def send_to_lm_studio(prompt: str, image_b64: str = None, model: str = "local-model") -> str:
    url = f"{LM_STUDIO_URL}/v1/chat/completions"
    user_content = []
    if image_b64:
        user_content.append({"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"}})
    user_content.append({"type": "text", "text": prompt})
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "You are a fair and experienced IELTS Writing examiner. Output only valid JSON."},
            {"role": "user", "content": user_content if image_b64 else prompt}
        ],
        "temperature": 0.2,
        "max_tokens": 700,
        "stream": False
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=LM_TIMEOUT) as resp:
        result = json.loads(resp.read().decode("utf-8"))
        return result["choices"][0]["message"]["content"].strip()

def parse_json_response(text: str) -> dict:
    text = re.sub(r'```(?:json)?', '', text).strip().rstrip('`')
    try:
        match = re.search(r'\{[\s\S]+\}', text)
        if match:
            return json.loads(match.group())
        return json.loads(text)
    except:
        return {}

def to_band(v) -> int:
    try:
        return max(0, min(9, int(float(v))))
    except:
        return 0

def calc_overall(scores: dict, keys: list) -> int:
    vals = [scores[k] for k in keys if k in scores]
    return int(sum(vals) / len(vals)) if vals else 0

# ========== Evaluation ==========

def evaluate_task1(text: str, topic: str, has_image: bool, image_b64: str = None) -> dict:
    image_line = (
        "YES — a visual is attached. Evaluate Task Achievement based on how accurately and fully the student described the key features."
        if has_image else "NO — no visual. Evaluate based on the written response alone."
    )
    prompt = f"""You are a certified IELTS Writing examiner with experience in official IELTS assessment.

Evaluate the following IELTS Writing Task 1 essay according to official IELTS band descriptors.

Be objective and evidence-based.
Do NOT be overly harsh.
Do NOT artificially lower scores.
Score according to real IELTS standards used in official exams.

TASK 1 PROMPT:
{topic}

Visual included:
{image_line}

STUDENT ESSAY:
\"\"\" 
{text}
\"\"\"

Evaluate using these 4 criteria:

1. Task Achievement
2. Coherence & Cohesion
3. Lexical Resource
4. Grammatical Range & Accuracy

Important calibration guidelines:

- Band 6: Covers main features, some inaccuracies, clear structure.
- Band 7: Clearly highlights key features, good overview, logically organised, minor errors.
- Band 8: Fully addresses task, well-selected data, strong language control.

Scoring rules:

- Each criterion must be scored from 0 to 9
- Use increments of 0.5
- Base the score on overall performance, not isolated mistakes
- Minor grammar mistakes should NOT automatically reduce band below 7
- Do not punish natural writing style
- Do not expect perfection for Band 7

Overall band rules:

- overall = average of 4 criteria
- Round to nearest 0.5 (standard IELTS rounding)

Return ONLY valid JSON in this exact format:

{{
  "task_achievement": 0.0,
  "coherence": 0.0,
  "lexical": 0.0,
  "grammar": 0.0,
  "overall": 0.0
}}

Do not include explanations.
Do not include markdown.
Output valid JSON only."""

    resp = send_to_lm_studio(prompt, image_b64=image_b64 if has_image else None)
    data = parse_json_response(resp)
    keys = ["task_achievement", "coherence", "lexical", "grammar"]
    scores = {k: to_band(data[k]) for k in keys if k in data}
    if "overall" in data:
        scores["overall"] = to_band(data["overall"])
    elif len(scores) == 4:
        scores["overall"] = calc_overall(scores, keys)
    scores["feedback"] = data.get("feedback", "")
    return scores

def evaluate_task2(text: str, topic: str) -> dict:
    prompt = f"""You are a certified IELTS Writing examiner with experience in official IELTS assessment.

Evaluate the following IELTS Writing Task 2 essay according to official IELTS band descriptors.

Be objective and evidence-based.
Do NOT be overly harsh.
Do NOT artificially lower scores.
Score according to real IELTS standards used in official exams.

TASK 2 PROMPT:
{topic}

STUDENT ESSAY:
\"\"\" 
{text}
\"\"\"

Evaluate using these 4 criteria:

1. Task Response
2. Coherence & Cohesion
3. Lexical Resource
4. Grammatical Range & Accuracy

Important calibration guidelines:

- Band 6: Clear position, relevant ideas, some development, noticeable language errors but meaning clear.
- Band 7: Clear position throughout, well-developed arguments, good vocabulary range, grammar errors minor and do not reduce clarity.
- Band 8: Fully developed response, wide vocabulary range, rare grammar errors.

Scoring rules:

- Each criterion must be scored from 0 to 9
- Use increments of 0.5
- Base the score on overall performance, not isolated mistakes
- Minor grammar mistakes should NOT automatically reduce band below 7
- Do not punish natural writing style
- Do not expect perfection for Band 7

Overall band rules:

- overall = average of 4 criteria
- Round to nearest 0.5 (standard IELTS rounding)

Return ONLY valid JSON in this exact format:

{{
  "task_response": 0.0,
  "coherence": 0.0,
  "lexical": 0.0,
  "grammar": 0.0,
  "overall": 0.0
}}

Do not include explanations.
Do not include markdown.
Output valid JSON only."""

    resp = send_to_lm_studio(prompt)
    data = parse_json_response(resp)
    keys = ["task_response", "coherence", "lexical", "grammar"]
    scores = {k: to_band(data[k]) for k in keys if k in data}
    if "overall" in data:
        scores["overall"] = to_band(data["overall"])
    elif len(scores) == 4:
        scores["overall"] = calc_overall(scores, keys)
    scores["feedback"] = data.get("feedback", "")
    return scores

# ========== DOCX parsing ==========

def parse_docx(filepath: str) -> list:
    doc = Document(filepath)
    full_text = "\n".join([p.text for p in doc.paragraphs])
    students = []
    blocks = re.split(r'-{10,}', full_text)
    for block in blocks:
        block = block.strip()
        if not block:
            continue
        sm = re.search(r'Student:\s*(.+)', block)
        im = re.search(r'Student ID:\s*(\S+)', block)
        if not sm:
            continue
        t1m = re.search(r'Task 1 Text:\s*([\s\S]*?)(?=Task 2 Text:|$)', block)
        t2m = re.search(r'Task 2 Text:\s*([\s\S]*?)$', block)
        t1 = t1m.group(1).strip() if t1m else ""
        t2 = t2m.group(1).strip() if t2m else ""
        if sm.group(1).strip() and (t1 or t2):
            students.append({
                "student": sm.group(1).strip(),
                "student_id": im.group(1).strip() if im else "",
                "task1": t1, "task2": t2
            })
    return students

# ========== Output writers ==========

def write_xlsx_results(template_path: str, results: list, output_path: str):
    wb = load_workbook(template_path)
    ws = wb.active
    header_row = None
    col_map = {}
    for row in ws.iter_rows():
        for cell in row:
            if cell.value and isinstance(cell.value, str):
                col_map[cell.value.strip()] = cell.column
                header_row = cell.row
        if col_map:
            break
    by_id = {r["student_id"]: r for r in results}
    by_name = {r["student"]: r for r in results}
    fill = PatternFill("solid", fgColor="E2EFDA")
    for row in ws.iter_rows(min_row=(header_row or 1) + 1):
        sid = name = None
        for cell in row:
            for h, c in col_map.items():
                if c == cell.column:
                    if h == "Student ID": sid = cell
                    if h == "Student Name": name = cell
        if not sid:
            continue
        sid_val = str(sid.value).strip() if sid.value else ""
        name_val = str(name.value).strip() if name and name.value else ""
        res = by_id.get(sid_val) or by_name.get(name_val)
        if not res:
            continue
        t1 = res.get("task1_scores", {})
        t2 = res.get("task2_scores", {})
        fm = {
            "Task 1 Task Achievement": t1.get("task_achievement"),
            "Task 1 Coherence and Cohesion": t1.get("coherence"),
            "Task 1 Lexical Resources": t1.get("lexical"),
            "Task 1 Grammatical Range and Accuracy": t1.get("grammar"),
            "Task 1 Overall": t1.get("overall"),
            "Task 1 Feedback": t1.get("feedback"),
            "Task 2 Task Response": t2.get("task_response"),
            "Task 2 Coherence and Cohesion": t2.get("coherence"),
            "Task 2 Lexical Resources": t2.get("lexical"),
            "Task 2 Grammatical Range and Accuracy": t2.get("grammar"),
            "Task 2 Overall": t2.get("overall"),
            "Task 2 Feedback": t2.get("feedback"),
        }
        for cell in row:
            for h, c in col_map.items():
                if c == cell.column and h in fm and fm[h] is not None:
                    cell.value = fm[h]; cell.fill = fill
    wb.save(output_path)

def write_docx_results(results: list, output_path: str):
    doc = Document()
    doc.add_heading("IELTS Writing Assessment Results", 0)
    for r in results:
        doc.add_heading(f"{r['student']} ({r['student_id']})", level=1)
        for tkey, title, criteria in [
            ("task1_scores", "Task 1", [("Task Achievement","task_achievement"),("Coherence & Cohesion","coherence"),("Lexical Resource","lexical"),("Grammar","grammar"),("Overall","overall")]),
            ("task2_scores", "Task 2", [("Task Response","task_response"),("Coherence & Cohesion","coherence"),("Lexical Resource","lexical"),("Grammar","grammar"),("Overall","overall")]),
        ]:
            sc = r.get(tkey, {})
            if sc and not sc.get("error"):
                doc.add_heading(f"{title} Scores", level=2)
                tbl = doc.add_table(rows=1, cols=2); tbl.style = 'Table Grid'
                tbl.rows[0].cells[0].text = "Criterion"; tbl.rows[0].cells[1].text = "Score"
                for nm, k in criteria:
                    row = tbl.add_row().cells; row[0].text = nm; row[1].text = str(sc.get(k, "—"))
                if sc.get("feedback"):
                    doc.add_heading("Examiner Feedback", level=3)
                    doc.add_paragraph(sc["feedback"])
        doc.add_paragraph()
    doc.save(output_path)

# ========== Background task ==========

def run_grading(essays, task1_topic, task2_topic, has_image, image_b64, xlsx_path, session_name):
    global progress_state
    progress_state.update({"running": True, "total": len(essays), "done": 0, "results": [], "error": None, "current": "Starting...", "current_phase": "starting"})
    results = []
    try:
        for i, essay in enumerate(essays):
            progress_state["current"] = essay['student']
            progress_state["current_phase"] = "task1"
            result = dict(essay)
            if essay.get("task1"):
                try:
                    result["task1_scores"] = evaluate_task1(essay["task1"], task1_topic, has_image, image_b64)
                except Exception as e:
                    result["task1_scores"] = {"error": str(e)}
            progress_state["current_phase"] = "task2"
            if essay.get("task2"):
                try:
                    result["task2_scores"] = evaluate_task2(essay["task2"], task2_topic)
                except Exception as e:
                    result["task2_scores"] = {"error": str(e)}
            result["status"] = "done"
            results.append(result)
            progress_state["done"] = i + 1
            progress_state["results"] = list(results)

        os.makedirs(OUTPUT_DIR, exist_ok=True)
        if xlsx_path and os.path.exists(xlsx_path):
            try:
                write_xlsx_results(xlsx_path, results, os.path.join(OUTPUT_DIR, "results.xlsx"))
            except Exception as e:
                progress_state["xlsx_error"] = str(e)
        write_docx_results(results, os.path.join(OUTPUT_DIR, "results.docx"))

        save_session_to_history({
            "id": datetime.datetime.now().strftime("%Y%m%d_%H%M%S"),
            "name": session_name,
            "date": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
            "task1_topic": task1_topic,
            "task2_topic": task2_topic,
            "student_count": len(results),
            "results": results
        })

        progress_state.update({"current": "Done!", "current_phase": "done", "running": False})
    except Exception as e:
        progress_state.update({"error": str(e), "running": False})

# ========== Routes ==========

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/upload", methods=["POST"])
def upload():
    essays_file = request.files.get("essays_file")
    xlsx_file   = request.files.get("xlsx_file")
    task1_image = request.files.get("task1_image")
    task1_topic = request.form.get("task1_topic", "").strip()
    task2_topic = request.form.get("task2_topic", "").strip()
    has_image   = request.form.get("has_image") == "yes"
    session_name = request.form.get("session_name", "").strip() or datetime.datetime.now().strftime("Session %d %b %Y")

    if not essays_file or not task1_topic or not task2_topic:
        return jsonify({"error": "Missing required fields"}), 400

    os.makedirs(UPLOAD_DIR, exist_ok=True)
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    essays_path = os.path.join(UPLOAD_DIR, "essays.docx")
    essays_file.save(essays_path)

    xlsx_path = None
    if xlsx_file and xlsx_file.filename:
        xlsx_path = os.path.join(UPLOAD_DIR, "template.xlsx")
        xlsx_file.save(xlsx_path)

    image_b64 = None
    if task1_image and task1_image.filename:
        image_b64 = base64.b64encode(task1_image.read()).decode("utf-8")

    try:
        essays = parse_docx(essays_path)
    except Exception as e:
        return jsonify({"error": f"Failed to parse DOCX: {e}"}), 400

    if not essays:
        return jsonify({"error": "No essays found in the document"}), 400

    global progress_state
    progress_state = {"running": True, "total": len(essays), "done": 0, "current": "Starting...", "current_phase": "starting", "results": [], "error": None}

    threading.Thread(target=run_grading, args=(essays, task1_topic, task2_topic, has_image, image_b64, xlsx_path, session_name), daemon=True).start()
    return jsonify({"ok": True, "total": len(essays)})

@app.route("/progress")
def progress():
    return jsonify(progress_state)

@app.route("/download/<filename>")
def download(filename):
    filename = os.path.basename(filename)
    path = os.path.join(OUTPUT_DIR, filename)
    if os.path.exists(path):
        return send_file(path, as_attachment=True)
    return jsonify({"error": f"File not ready yet: {filename}. Try again in a moment."}), 404

@app.route("/history")
def get_history():
    return jsonify(load_history())

@app.route("/lm_test")
def lm_test():
    try:
        resp = send_to_lm_studio("Reply with just the word: OK")
        return jsonify({"result": resp})
    except Exception as e:
        return jsonify({"result": f"ERROR: {e}"})

if __name__ == "__main__":
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    app.run(debug=True, port=5050, use_reloader=False)
