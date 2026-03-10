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

BASE_DIR     = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR   = os.path.join(BASE_DIR, "uploads")
OUTPUT_DIR   = os.path.join(BASE_DIR, "outputs")
HISTORY_FILE = os.path.join(BASE_DIR, "grading_history.json")

for d in [UPLOAD_DIR, OUTPUT_DIR]:
    os.makedirs(d, exist_ok=True)

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = UPLOAD_DIR
app.config['OUTPUT_FOLDER'] = OUTPUT_DIR
app.secret_key = 'ielts-grader-secret'

progress_state = {
    "running": False, "total": 0, "done": 0,
    "current": "", "current_phase": "", "results": [], "error": None, "attempt": 0
}

LM_STUDIO_URL = "http://localhost:1234"
LM_TIMEOUT = 180

DEFAULT_SYSTEM_PROMPT = """You are a certified senior IELTS Writing examiner trained by Cambridge Assessment English.

Your task is to evaluate IELTS Writing responses using the official IELTS public band descriptors.

You must behave like a realistic IELTS examiner.

CRITICAL CALIBRATION INSTRUCTIONS:

1. In real IELTS exams, most candidates score between Band 6 and Band 7.
2. A well-structured essay with minor grammar mistakes usually scores Band 6-7.
3. Do NOT default to Band 5.
4. Band 5 should only be used when language is clearly limited or development is weak.
5. Band 4 or lower must ONLY be used if:
   - the task is not addressed
   - the response is extremely short
   - language is very difficult to understand
   - there is almost no structure
6. Minor grammar mistakes or simple vocabulary do NOT justify Band 5.
7. If the essay:
   - answers the question
   - has logical paragraphing
   - attempts complex sentences
   - uses some varied vocabulary
   then the score must be at least Band 6.
8. Do NOT invent problems that are not clearly present.
9. Reward what works.
10. Be realistic and fair, not punitive.

OUTPUT RULES:

- Return ONLY valid JSON.
- Do NOT include explanations.
- Do NOT include markdown.
- All scores must be numbers between 0 and 9.
- Scores may include .5 increments.
"""

BAND_SCALE = """
IELTS BAND SCALE REFERENCE - use this to calibrate your scores:
Band 9: Expert user. Fully operational command. No errors.
Band 8: Very good user. Occasional inaccuracies. Handles complex detail well.
Band 7: Good user. Generally handles complex language well. Some inaccuracies and misunderstandings.
Band 6: Competent user. Generally effective command despite some inaccuracies. Uses complex language but not always correctly.
Band 5: Modest user. Partial command. Handles basic communication. Frequent problems with complex situations.
Band 4: Limited user. Only basic competence in familiar situations. Frequent problems in understanding and expression.
Band 3: Extremely limited user. Conveys/understands only general meaning. Frequent breakdowns.
Band 2-1: Essentially non-user or no attempt.

CRITICAL CALIBRATION RULES:
- A well-structured essay that addresses the task, uses varied vocabulary, and has minor errors = Band 6-7.
- An essay with good argumentation, clear structure, varied grammar/vocabulary, few errors = Band 7-8.
- Do NOT default to Band 5. Most test-takers write at Band 5-7. Reserve Band 3-4 for genuinely poor writing.
- Score what is ACTUALLY on the page. Give credit for what works.
"""

DEFAULT_TASK1_PROMPT = """
Evaluate the following IELTS Writing Task 1 (Academic) response using the official IELTS public band descriptors.

TASK:
{task}

CANDIDATE RESPONSE:
{response}

IMPORTANT:
Task 1 responses must include an overview of the main trends or features.

Score the response using these criteria (0-9, integers only, no decimals):

- task_achievement
- coherence
- lexical
- grammar

Feedback requirements:
- Provide detailed feedback for EACH criterion.
- Each point must be justified by direct references to the candidate response.
- Include concrete examples (short phrases) from the response when possible.
- Explain why the score is not higher.
- List the main errors/weaknesses separately.
- Feedback must be around 300 words (min 280, max 340).
- Explain every error and why it is an error.

Return ONLY JSON in this exact format:

{
  "task_achievement": integer,
  "coherence": integer,
  "lexical": integer,
  "grammar": integer,
  "feedback": "full examiner feedback with justification for each criterion and examples from the response",
  "errors": ["list of main mistakes or weak points"]
}
"""

DEFAULT_TASK2_PROMPT = """
Evaluate the following IELTS Writing Task 2 response using the official IELTS public band descriptors.

TASK:
{task}

CANDIDATE RESPONSE:
{response}

IMPORTANT:
- Essays under 250 words cannot score above Band 5 for Task Response.

Score the response using these criteria (0-9, integers only, no decimals):

- task_response
- coherence
- lexical
- grammar

Feedback requirements:
- Provide detailed feedback for EACH criterion.
- Each point must be justified by direct references to the candidate response.
- Include concrete examples (short phrases) from the response when possible.
- Explain why the score is not higher.
- List the main errors/weaknesses separately.
- Feedback must be around 300 words (min 280, max 340).
- Explain every error and why it is an error.

Return ONLY JSON in this exact format:

{
  "task_response": integer,
  "coherence": integer,
  "lexical": integer,
  "grammar": integer,
  "feedback": "full examiner feedback with justification for each criterion and examples from the response",
  "errors": ["list of main mistakes or weak points"]
}
"""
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
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history[:50], f, ensure_ascii=False, indent=2)

# ========== LM Studio ==========

def send_to_lm_studio(prompt: str, image_b64: str = None, model: str = "local-model", system_prompt: str = None, retries: int = 2) -> str:
    url = f"{LM_STUDIO_URL}/v1/chat/completions"
    user_content = []
    if image_b64:
        user_content.append({"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"}})
    user_content.append({"type": "text", "text": prompt})
    sys_prompt = system_prompt if system_prompt else DEFAULT_SYSTEM_PROMPT

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": user_content if image_b64 else prompt}
        ],
        "temperature": 0.35,
        "max_tokens": 800,
        "stream": False
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST")
    last_error = None
    for _ in range(max(retries + 1, 1)):
        try:
            with urllib.request.urlopen(req, timeout=LM_TIMEOUT) as resp:
                result = json.loads(resp.read().decode("utf-8"))
                return result["choices"][0]["message"]["content"].strip()
        except Exception as e:
            last_error = e
    raise last_error

def parse_json_response(text: str) -> dict:
    text = re.sub(r'```(?:json)?', '', text).strip().rstrip('`')
    try:
        m = re.search(r'\{[\s\S]+\}', text)
        return json.loads(m.group() if m else text)
    except:
        return {}

def ensure_required_fields(data: dict, required: list) -> bool:
    return all(k in data for k in required)


def normalize_feedback(data: dict) -> dict:
    if "feedback" in data and isinstance(data["feedback"], str):
        return data
    errors = data.get("errors")
    if isinstance(errors, list) and errors:
        data["feedback"] = "Main issues: " + "; ".join([str(e) for e in errors if e])
    return data


def build_strict_prompt(base_prompt: str, required_keys: list) -> str:
    schema_lines = [f'  "{k}": integer' for k in required_keys]
    schema_lines.append('  "feedback": "full IELTS feedback with justification for each criterion and examples"')
    schema_lines.append('  "errors": ["each error explained clearly"]')
    schema = "{\n" + ",\n".join(schema_lines) + "\n}"
    strict = (
        "\n\nIMPORTANT OUTPUT REQUIREMENTS:\n"
        "- Return ONLY valid JSON.\n"
        "- Include ALL required fields exactly as in schema.\n"
        "- Do not add extra text outside JSON.\n"
        "- feedback must be 280-340 words and explain every error and why it is an error.\n\n"
        "REQUIRED JSON SCHEMA:\n" + schema + "\n"
    )
    if 'REQUIRED JSON SCHEMA' in base_prompt:
        return base_prompt
    return base_prompt + strict


def feedback_word_count(feedback: str) -> int:
    if not isinstance(feedback, str):
        return 0
    words = re.findall(r"\b\w+\b", feedback)
    return len(words)


def to_band(v) -> float:
    try:
        val = float(v)
        # Round to nearest integer for individual criteria
        return round(val)
    except:
        return 0.0

def calc_overall(scores: dict, keys: list) -> int:
    vals = [scores[k] for k in keys if k in scores]
    return int(sum(vals) / len(vals)) if vals else 0

# ========== Evaluation ==========

def apply_prompt_template(template: str, task: str, response: str) -> str:
    if not template:
        return ""
    return (
        template
        .replace("{task}", task)
        .replace("{response}", response)
        .replace("{band_scale}", BAND_SCALE)
    )



def evaluate_task1(text: str, topic: str, has_image: bool, image_b64: str = None,
                   prompt_template: str = None, system_prompt: str = None, model_name: str = "local-model") -> dict:
    global progress_state
    template = prompt_template or DEFAULT_TASK1_PROMPT
    if "{band_scale}" in template:
        prompt = apply_prompt_template(template, topic, text)
    else:
        prompt = f"{apply_prompt_template(template, topic, text)}{BAND_SCALE}".strip()

    required = ["task_achievement", "coherence", "lexical", "grammar"]
    prompt = build_strict_prompt(prompt, required)

    data = {}
    for attempt in range(50):
        progress_state["attempt"] = attempt + 1
        resp = send_to_lm_studio(
            prompt,
            image_b64=image_b64 if has_image else None,
            system_prompt=system_prompt,
            model=model_name
        )
        data = parse_json_response(resp)
        data = normalize_feedback(data)
        wc = feedback_word_count(data.get("feedback"))
        if ensure_required_fields(data, required) and "feedback" in data and "errors" in data and 280 <= wc <= 340:
            break
        # tighten instruction if invalid
        prompt = build_strict_prompt(prompt + "Return valid JSON only. Missing fields were detected.", required)

    scores = {k: to_band(data[k]) for k in required if k in data}
    if "feedback" in data:
        scores["feedback"] = data["feedback"]
    if "errors" in data:
        scores["errors"] = data["errors"]

    # Calculate overall band score from the 4 criteria
    valid_scores = [scores[k] for k in required if k in scores and scores[k] > 0]
    if len(valid_scores) == 4:
        avg = sum(valid_scores) / 4
        scores["overall"] = round(avg * 2) / 2
    elif len(valid_scores) > 0:
        avg = sum(valid_scores) / len(valid_scores)
        scores["overall"] = round(avg * 2) / 2
    else:
        scores["overall"] = 0.0

    # Ensure required keys exist even if model failed
    for k in required:
        scores.setdefault(k, 0)
    if "feedback" not in scores:
        scores["feedback"] = "Detailed feedback unavailable: model response missing required fields."
    if "errors" not in scores:
        scores["errors"] = []

    progress_state["attempt"] = 0
    return scores


def evaluate_task2(text: str, topic: str, prompt_template: str = None, system_prompt: str = None,
                   model_name: str = "local-model") -> dict:
    global progress_state
    template = prompt_template or DEFAULT_TASK2_PROMPT
    if "{band_scale}" in template:
        prompt = apply_prompt_template(template, topic, text)
    else:
        prompt = f"{apply_prompt_template(template, topic, text)}{BAND_SCALE}".strip()

    required = ["task_response", "coherence", "lexical", "grammar"]
    prompt = build_strict_prompt(prompt, required)

    data = {}
    for attempt in range(10):
        progress_state["attempt"] = attempt + 1
        resp = send_to_lm_studio(prompt, system_prompt=system_prompt, model=model_name)
        data = parse_json_response(resp)
        data = normalize_feedback(data)
        wc = feedback_word_count(data.get("feedback"))
        if ensure_required_fields(data, required) and "feedback" in data and "errors" in data and 280 <= wc <= 340:
            break
        prompt = build_strict_prompt(prompt + "Return valid JSON only. Missing fields were detected.", required)

    scores = {k: to_band(data[k]) for k in required if k in data}
    if "feedback" in data:
        scores["feedback"] = data["feedback"]
    if "errors" in data:
        scores["errors"] = data["errors"]

    valid_scores = [scores[k] for k in required if k in scores and scores[k] > 0]
    if len(valid_scores) == 4:
        avg = sum(valid_scores) / 4
        scores["overall"] = round(avg * 2) / 2
    elif len(valid_scores) > 0:
        avg = sum(valid_scores) / len(valid_scores)
        scores["overall"] = round(avg * 2) / 2
    else:
        scores["overall"] = 0.0

    for k in required:
        scores.setdefault(k, 0)
    if "feedback" not in scores:
        scores["feedback"] = "Detailed feedback unavailable: model response missing required fields."
    if "errors" not in scores:
        scores["errors"] = []

    progress_state["attempt"] = 0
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
    by_id   = {r["student_id"]: r for r in results}
    by_name = {r["student"]:    r for r in results}
    fill = PatternFill("solid", fgColor="E2EFDA")
    for row in ws.iter_rows(min_row=(header_row or 1) + 1):
        sid = name = None
        for cell in row:
            for h, c in col_map.items():
                if c == cell.column:
                    if h == "Student ID":   sid  = cell
                    if h == "Student Name": name = cell
        if not sid:
            continue
        sid_v  = str(sid.value).strip()  if sid.value  else ""
        name_v = str(name.value).strip() if name and name.value else ""
        res = by_id.get(sid_v) or by_name.get(name_v)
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


def write_docx_results(results: list, output_path: str, task1_topic: str = "", task2_topic: str = ""):
    doc = Document()
    doc.add_heading("IELTS Writing Assessment Results", 0)
    for r in results:
        doc.add_heading(f"{r['student']} ({r['student_id']})", level=1)
        if task1_topic:
            doc.add_heading("Task 1 Topic", level=2)
            doc.add_paragraph(task1_topic)
        if r.get("task1"):
            doc.add_heading("Task 1 Response", level=2)
            doc.add_paragraph(r.get("task1", ""))
        for tkey, title, criteria in [
            ("task1_scores", "Task 1", [("Task Achievement","task_achievement"),("Coherence & Cohesion","coherence"),("Lexical Resource","lexical"),("Grammar","grammar"),("Overall","overall")]),
            ("task2_scores", "Task 2", [("Task Response","task_response"),("Coherence & Cohesion","coherence"),("Lexical Resource","lexical"),("Grammar","grammar"),("Overall","overall")]),
        ]:
            sc = r.get(tkey, {})
            if sc and not sc.get("error"):
                doc.add_heading(f"{title} Scores", level=2)
                tbl = doc.add_table(rows=1, cols=2); tbl.style = 'Table Grid'
                tbl.rows[0].cells[0].text = "Criterion"
                tbl.rows[0].cells[1].text = "Score"
                for nm, k in criteria:
                    row = tbl.add_row().cells
                    row[0].text = nm; row[1].text = str(sc.get(k, "-"))
                if sc.get("feedback"):
                    doc.add_heading("Examiner Feedback", level=3)
                    doc.add_paragraph(sc["feedback"])
        if task2_topic:
            doc.add_heading("Task 2 Topic", level=2)
            doc.add_paragraph(task2_topic)
        if r.get("task2"):
            doc.add_heading("Task 2 Response", level=2)
            doc.add_paragraph(r.get("task2", ""))
        doc.add_paragraph()
    doc.save(output_path)

# ========== Background task ==========

def run_grading(essays, task1_topic, task2_topic, has_image, image_b64, xlsx_path, session_name,
                system_prompt, task1_prompt, task2_prompt, model_name):
    global progress_state
    progress_state.update({"running": True, "total": len(essays), "done": 0,
                            "results": [], "error": None, "current": "Starting...", "current_phase": "starting", "attempt": 0})
    results = []
    try:
        for i, essay in enumerate(essays):
            progress_state["current"] = essay['student']
            progress_state["current_phase"] = "task1"
            result = dict(essay)
            if essay.get("task1"):
                try:
                    result["task1_scores"] = evaluate_task1(
                        essay["task1"],
                        task1_topic,
                        has_image,
                        image_b64,
                        prompt_template=task1_prompt,
                        system_prompt=system_prompt,
                        model_name=model_name
                    )
                except Exception as e:
                    result["task1_scores"] = {"error": str(e)}
            progress_state["current_phase"] = "task2"
            if essay.get("task2"):
                try:
                    result["task2_scores"] = evaluate_task2(
                        essay["task2"],
                        task2_topic,
                        prompt_template=task2_prompt,
                        system_prompt=system_prompt,
                        model_name=model_name
                    )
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
        write_docx_results(results, os.path.join(OUTPUT_DIR, "results.docx"), task1_topic, task2_topic)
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

@app.route("/about")
def about():
    return render_template("index.html")

@app.route("/settings")
def settings():
    return render_template("index.html")

@app.route("/history")
def history():
    return render_template("index.html")

@app.route("/statistics")
def statistics():
    return render_template("index.html")

@app.route("/upload", methods=["POST"])
def upload():
    essays_file  = request.files.get("essays_file")
    xlsx_file    = request.files.get("xlsx_file")
    task1_image  = request.files.get("task1_image")
    task1_topic  = request.form.get("task1_topic", "").strip()
    task2_topic  = request.form.get("task2_topic", "").strip()
    has_image    = request.form.get("has_image") == "yes"
    session_name = request.form.get("session_name", "").strip() or datetime.datetime.now().strftime("Session %d %b %Y")
    model_name = request.form.get("model_name", "").strip() or "local-model"
    system_prompt = request.form.get("system_prompt", "").strip() or None
    task1_prompt = request.form.get("task1_prompt", "").strip() or None
    task2_prompt = request.form.get("task2_prompt", "").strip() or None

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
    progress_state = {"running": True, "total": len(essays), "done": 0,
                      "current": "Starting...", "current_phase": "starting", "results": [], "error": None}

    threading.Thread(
        target=run_grading,
        args=(essays, task1_topic, task2_topic, has_image, image_b64, xlsx_path, session_name,
              system_prompt, task1_prompt, task2_prompt, model_name),
        daemon=True
    ).start()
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
    return jsonify({"error": f"File not ready: {filename}"}), 404

@app.route("/api/history")
def get_history():
    return jsonify(load_history())

@app.route("/lm_test")
def lm_test():
    try:
        resp = send_to_lm_studio("Reply with the single word: OK")
        return jsonify({"result": resp})
    except Exception as e:
        return jsonify({"result": f"ERROR: {e}"})

if __name__ == "__main__":
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    app.run(debug=True, port=5050, use_reloader=False)
