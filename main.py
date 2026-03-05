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
SETTINGS_FILE = os.path.join(BASE_DIR, "settings.json")

for d in [UPLOAD_DIR, OUTPUT_DIR]:
    os.makedirs(d, exist_ok=True)

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = UPLOAD_DIR
app.config['OUTPUT_FOLDER'] = OUTPUT_DIR
app.secret_key = 'ielts-grader-secret'

# Load settings
def load_settings():
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return get_default_settings()
    return get_default_settings()

def get_default_settings():
    return {
        "neural_network": {
            "model": "local-model",
            "temperature": 0.35,
            "max_tokens": 800,
            "timeout": 180,
            "lm_studio_url": "http://localhost:1234"
        },
        "prompts": {
            "task1_system": "You are a certified senior IELTS Writing examiner trained by Cambridge Assessment English.\n\nYou must evaluate writing using official IELTS public band descriptors.\n\nCRITICAL CALIBRATION INSTRUCTIONS:\n\n1. In real IELTS exams, most candidates score between Band 6 and Band 7.\n2. A well-structured, clear essay with minor grammar mistakes is Band 6–7.\n3. Do NOT default to Band 5.\n4. Band 5 is for clearly limited language with frequent noticeable errors.\n5. Band 4 or lower must ONLY be used if:\n   - The task is not addressed,\n   - The response is extremely short,\n   - Language is very difficult to understand,\n   - There is almost no structure.\n\n6. Minor grammar mistakes, repetition, or simple vocabulary DO NOT justify Band 5.\n7. If the essay:\n   - answers the question,\n   - has logical paragraphing,\n   - uses some complex sentences,\n   - shows attempt at varied vocabulary,\n   then it is at least Band 6.\n\n8. Do NOT invent problems that are not clearly present.\n9. Reward what works.\n10. Be realistic, not punitive.\n\nYou MUST return ONLY valid JSON.\nNo explanations.\nNo markdown.\nNo commentary.",
            "task2_system": "You are a certified senior IELTS Writing examiner trained by Cambridge Assessment English.\n\nYou must evaluate writing using official IELTS public band descriptors.\n\nCRITICAL CALIBRATION INSTRUCTIONS:\n\n1. In real IELTS exams, most candidates score between Band 6 and Band 7.\n2. A well-structured, clear essay with minor grammar mistakes is Band 6–7.\n3. Do NOT default to Band 5.\n4. Band 5 is for clearly limited language with frequent noticeable errors.\n5. Band 4 or lower must ONLY be used if:\n   - The task is not addressed,\n   - The response is extremely short,\n   - Language is very difficult to understand,\n   - There is almost no structure.\n\n6. Minor grammar mistakes, repetition, or simple vocabulary DO NOT justify Band 5.\n7. If the essay:\n   - answers the question,\n   - has logical paragraphing,\n   - uses some complex sentences,\n   - shows attempt at varied vocabulary,\n   then it is at least Band 6.\n\n8. Do NOT invent problems that are not clearly present.\n9. Reward what works.\n10. Be realistic, not punitive.\n\nYou MUST return ONLY valid JSON.\nNo explanations.\nNo markdown.\nNo commentary.",
            "task1_template": "Evaluate the following IELTS Writing Task 1 (Academic) response. Imagine the candidate was given this topic and image (if provided) and wrote the response below. You are a certified senior IELTS Writing examiner trained by Cambridge Assessment English. Use the official IELTS public band descriptors to evaluate the response.\nDO NOT OVERESTIMATE STUDENT's RESPONSES NOT ALL OF THEM DESERVES 8 or even 7 \n\nTASK:\n{topic}\n\nCANDIDATE RESPONSE:\n{text}\n\nScore the response using these 4 criteria (0–9, allow .5):\n\n- task_achievement\n- coherence\n- lexical\n- grammar\n\nReturn ONLY JSON:\n\n{{\n  \"task_achievement\": <score>,\n  \"coherence\": <score>,\n  \"lexical\": <score>,\n  \"grammar\": <score>\n}}",
            "task2_template": "Evaluate the following IELTS Writing Task 2 response. Imagine the essay is handwritten and scanned, so minor grammar mistakes or repetitions are common and do not necessarily indicate a low band. Use the official IELTS public band descriptors to evaluate the response.\nDO NOT OVERESTIMATE STUDENT's RESPONSES NOT ALL OF THEM DESERVES 8 or even 7 \n\nTASK:\n{topic}\n\nCANDIDATE RESPONSE:\n{text}\n\nScore the response using these 4 criteria (0–9, allow .5):\n\n- task_response\n- coherence\n- lexical\n- grammar\n\nReturn ONLY JSON:\n\n{{\n  \"task_response\": <score>,\n  \"coherence\": <score>,\n  \"lexical\": <score>,\n  \"grammar\": <score>\n}}"
        },
        "ui": {
            "theme": "light",
            "font_size": "medium",
            "animations": True
        }
    }

settings = load_settings()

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
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history[:50], f, ensure_ascii=False, indent=2)

# ========== LM Studio ==========

def send_to_lm_studio(prompt: str, image_b64: str = None, model: str = None, system_prompt: str = None) -> str:
    # Use settings or defaults
    nn_settings = settings.get("neural_network", {})
    url = f"{nn_settings.get('lm_studio_url', 'http://localhost:1234')}/v1/chat/completions"
    timeout = nn_settings.get("timeout", 180)
    
    user_content = []
    if image_b64:
        user_content.append({"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"}})
    user_content.append({"type": "text", "text": prompt})
    
    # Use provided system_prompt or default from settings or fallback
    default_system = """You are a certified senior IELTS Writing examiner trained by Cambridge Assessment English.

You must evaluate writing using official IELTS public band descriptors.

CRITICAL CALIBRATION INSTRUCTIONS:

1. In real IELTS exams, most candidates score between Band 6 and Band 7.
2. A well-structured, clear essay with minor grammar mistakes is Band 6–7.
3. Do NOT default to Band 5.
4. Band 5 is for clearly limited language with frequent noticeable errors.
5. Band 4 or lower must ONLY be used if:
   - The task is not addressed,
   - The response is extremely short,
   - Language is very difficult to understand,
   - There is almost no structure.

6. Minor grammar mistakes, repetition, or simple vocabulary DO NOT justify Band 5.
7. If the essay:
   - answers the question,
   - has logical paragraphing,
   - uses some complex sentences,
   - shows attempt at varied vocabulary,
   then it is at least Band 6.

8. Do NOT invent problems that are not clearly present.
9. Reward what works.
10. Be realistic, not punitive.

You MUST return ONLY valid JSON.
No explanations.
No markdown.
No commentary."""
    
    payload = {
        "model": model or nn_settings.get("model", "local-model"),
        "messages": [
            {"role": "system", "content": system_prompt or nn_settings.get("system_prompt", default_system)},
            {"role": "user", "content": user_content if image_b64 else prompt}
        ],
        "temperature": nn_settings.get("temperature", 0.35),
        "max_tokens": nn_settings.get("max_tokens", 800),
        "stream": False
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        result = json.loads(resp.read().decode("utf-8"))
        return result["choices"][0]["message"]["content"].strip()

def parse_json_response(text: str) -> dict:
    text = re.sub(r'```(?:json)?', '', text).strip().rstrip('`')
    try:
        m = re.search(r'\{[\s\S]+\}', text)
        return json.loads(m.group() if m else text)
    except:
        return {}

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

BAND_SCALE = """
IELTS BAND SCALE REFERENCE — use this to calibrate your scores:
Band 9: Expert user. Fully operational command. No errors.
Band 8: Very good user. Occasional inaccuracies. Handles complex detail well.
Band 7: Good user. Generally handles complex language well. Some inaccuracies and misunderstandings.
Band 6: Competent user. Generally effective command despite some inaccuracies. Uses complex language but not always correctly.
Band 5: Modest user. Partial command. Handles basic communication. Frequent problems with complex situations.
Band 4: Limited user. Only basic competence in familiar situations. Frequent problems in understanding and expression.
Band 3: Extremely limited user. Conveys/understands only general meaning. Frequent breakdowns.
Band 2–1: Essentially non-user or no attempt.

CRITICAL CALIBRATION RULES:
- A well-structured essay that addresses the task, uses varied vocabulary, and has minor errors = Band 6–7.
- An essay with good argumentation, clear structure, varied grammar/vocabulary, few errors = Band 7–8.
- Do NOT default to Band 5. Most test-takers write at Band 5–7. Reserve Band 3–4 for genuinely poor writing.
- Score what is ACTUALLY on the page. Give credit for what works.
"""


def evaluate_task1(text: str, topic: str, has_image: bool, image_b64: str = None, include_feedback: bool = False) -> dict:
    # Get prompts from settings
    prompts = settings.get("prompts", {})
    system_prompt = prompts.get("task1_system", "You are a certified senior IELTS Writing examiner trained by Cambridge Assessment English.\n\nYou must evaluate writing using official IELTS public band descriptors.\n\nCRITICAL CALIBRATION INSTRUCTIONS:\n\n1. In real IELTS exams, most candidates score between Band 6 and Band 7.\n2. A well-structured, clear essay with minor grammar mistakes is Band 6–7.\n3. Do NOT default to Band 5.\n4. Band 5 is for clearly limited language with frequent noticeable errors.\n5. Band 4 or lower must ONLY be used if:\n   - The task is not addressed,\n   - The response is extremely short,\n   - Language is very difficult to understand,\n   - There is almost no structure.\n\n6. Minor grammar mistakes, repetition, or simple vocabulary DO NOT justify Band 5.\n7. If the essay:\n   - answers the question,\n   - has logical paragraphing,\n   - uses some complex sentences,\n   - shows attempt at varied vocabulary,\n   then it is at least Band 6.\n\n8. Do NOT invent problems that are not clearly present.\n9. Reward what works.\n10. Be realistic, not punitive.")
    
    template = prompts.get("task1_template", "Evaluate the following IELTS Writing Task 1 (Academic) response. Imagine the candidate was given this topic and image (if provided) and wrote the response below. You are a certified senior IELTS Writing examiner trained by Cambridge Assessment English. Use the official IELTS public band descriptors to evaluate the response.\nDO NOT OVERESTIMATE STUDENT's RESPONSES NOT ALL OF THEM DESERVES 8 or even 7 \n\nTASK:\n{topic}\n\nCANDIDATE RESPONSE:\n{text}\n\nScore the response using these 4 criteria (0–9, allow .5):\n\n- task_achievement\n- coherence\n- lexical\n- grammar\n\nReturn ONLY JSON:\n\n{{\n  \"task_achievement\": <score>,\n  \"coherence\": <score>,\n  \"lexical\": <score>,\n  \"grammar\": <score>\n}}")
    
    # Format the template with actual content
    prompt = template.format(topic=topic, text=text)
    
    # Send to LM Studio for scoring
    resp = send_to_lm_studio(prompt, image_b64=image_b64 if has_image else None, system_prompt=system_prompt)
    data = parse_json_response(resp)
    keys = ["task_achievement", "coherence", "lexical", "grammar"]
    scores = {k: to_band(data[k]) for k in keys if k in data}
    
    # Calculate overall band score from the 4 criteria
    valid_scores = [scores[k] for k in keys if k in scores and scores[k] > 0]
    if len(valid_scores) == 4:
        # Calculate average and round to nearest 0.5 for overall band
        avg = sum(valid_scores) / 4
        scores["overall"] = round(avg * 2) / 2
    elif len(valid_scores) > 0:
        # Calculate average and round to nearest 0.5 for overall band
        avg = sum(valid_scores) / len(valid_scores)
        scores["overall"] = round(avg * 2) / 2
    else:
        scores["overall"] = 0.0
    
    # Generate feedback if requested
    if include_feedback:
        feedback_template = prompts.get("feedback_template", "Provide detailed feedback for the following IELTS Writing response. Focus on specific strengths and areas for improvement based on the IELTS band descriptors. Be constructive and actionable.\n\nTASK:\n{topic}\n\nCANDIDATE RESPONSE:\n{text}\n\nFEEDBACK:")
        feedback_prompt = feedback_template.format(topic=topic, text=text)
        try:
            feedback_resp = send_to_lm_studio(feedback_prompt, system_prompt=system_prompt)
            scores["feedback"] = feedback_resp.strip()
        except Exception as e:
            scores["feedback"] = f"Feedback generation failed: {str(e)}"
    
    return scores


def evaluate_task2(text: str, topic: str, include_feedback: bool = False) -> dict:
    # Get prompts from settings
    prompts = settings.get("prompts", {})
    system_prompt = prompts.get("task2_system", "You are a certified senior IELTS Writing examiner trained by Cambridge Assessment English.\n\nYou must evaluate writing using official IELTS public band descriptors.\n\nCRITICAL CALIBRATION INSTRUCTIONS:\n\n1. In real IELTS exams, most candidates score between Band 6 and Band 7.\n2. A well-structured, clear essay with minor grammar mistakes is Band 6–7.\n3. Do NOT default to Band 5.\n4. Band 5 is for clearly limited language with frequent noticeable errors.\n5. Band 4 or lower must ONLY be used if:\n   - The task is not addressed,\n   - The response is extremely short,\n   - Language is very difficult to understand,\n   - There is almost no structure.\n\n6. Minor grammar mistakes, repetition, or simple vocabulary DO NOT justify Band 5.\n7. If the essay:\n   - answers the question,\n   - has logical paragraphing,\n   - uses some complex sentences,\n   - shows attempt at varied vocabulary,\n   then it is at least Band 6.\n\n8. Do NOT invent problems that are not clearly present.\n9. Reward what works.\n10. Be realistic, not punitive.")
    
    template = prompts.get("task2_template", "Evaluate the following IELTS Writing Task 2 response. Imagine the essay is handwritten and scanned, so minor grammar mistakes or repetitions are common and do not necessarily indicate a low band. Use the official IELTS public band descriptors to evaluate the response.\nDO NOT OVERESTIMATE STUDENT's RESPONSES NOT ALL OF THEM DESERVES 8 or even 7 \n\nTASK:\n{topic}\n\nCANDIDATE RESPONSE:\n{text}\n\nScore the response using these 4 criteria (0–9, allow .5):\n\n- task_response\n- coherence\n- lexical\n- grammar\n\nReturn ONLY JSON:\n\n{{\n  \"task_response\": <score>,\n  \"coherence\": <score>,\n  \"lexical\": <score>,\n  \"grammar\": <score>\n}}")
    
    # Format the template with actual content
    prompt = template.format(topic=topic, text=text)
    
    # Send to LM Studio for scoring
    resp = send_to_lm_studio(prompt, system_prompt=system_prompt)
    data = parse_json_response(resp)
    keys = ["task_response", "coherence", "lexical", "grammar"]
    scores = {k: to_band(data[k]) for k in keys if k in data}
    
    # Calculate overall band score from the 4 criteria
    valid_scores = [scores[k] for k in keys if k in scores and scores[k] > 0]
    if len(valid_scores) == 4:
        # Calculate average and round to nearest 0.5 for overall band
        avg = sum(valid_scores) / 4
        scores["overall"] = round(avg * 2) / 2
    elif len(valid_scores) > 0:
        # Calculate average and round to nearest 0.5 for overall band
        avg = sum(valid_scores) / len(valid_scores)
        scores["overall"] = round(avg * 2) / 2
    else:
        scores["overall"] = 0.0
    
    # Generate feedback if requested
    if include_feedback:
        feedback_template = prompts.get("feedback_template", "Provide detailed feedback for the following IELTS Writing response. Focus on specific strengths and areas for improvement based on the IELTS band descriptors. Be constructive and actionable.\n\nTASK:\n{topic}\n\nCANDIDATE RESPONSE:\n{text}\n\nFEEDBACK:")
        feedback_prompt = feedback_template.format(topic=topic, text=text)
        try:
            feedback_resp = send_to_lm_studio(feedback_prompt, system_prompt=system_prompt)
            scores["feedback"] = feedback_resp.strip()
        except Exception as e:
            scores["feedback"] = f"Feedback generation failed: {str(e)}"
    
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
                tbl.rows[0].cells[0].text = "Criterion"
                tbl.rows[0].cells[1].text = "Score"
                for nm, k in criteria:
                    row = tbl.add_row().cells
                    row[0].text = nm; row[1].text = str(sc.get(k, "—"))
                if sc.get("feedback"):
                    doc.add_heading("Examiner Feedback", level=3)
                    doc.add_paragraph(sc["feedback"])
        doc.add_paragraph()
    doc.save(output_path)

# ========== Background task ==========

def run_grading(essays, task1_topic, task2_topic, has_image, image_b64, xlsx_path, session_name, include_feedback=False):
    global progress_state
    progress_state.update({"running": True, "total": len(essays), "done": 0,
                            "results": [], "error": None, "current": "Starting...", "current_phase": "starting"})
    results = []
    try:
        for i, essay in enumerate(essays):
            progress_state["current"] = essay['student']
            progress_state["current_phase"] = "task1"
            result = dict(essay)
            if essay.get("task1"):
                try:
                    result["task1_scores"] = evaluate_task1(essay["task1"], task1_topic, has_image, image_b64, include_feedback)
                except Exception as e:
                    result["task1_scores"] = {"error": str(e)}
            progress_state["current_phase"] = "task2"
            if essay.get("task2"):
                try:
                    result["task2_scores"] = evaluate_task2(essay["task2"], task2_topic, include_feedback)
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
    essays_file  = request.files.get("essays_file")
    xlsx_file    = request.files.get("xlsx_file")
    task1_image  = request.files.get("task1_image")
    task1_topic  = request.form.get("task1_topic", "").strip()
    task2_topic  = request.form.get("task2_topic", "").strip()
    has_image    = request.form.get("has_image") == "yes"
    include_feedback = request.form.get("include_feedback") == "on"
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
    progress_state = {"running": True, "total": len(essays), "done": 0,
                      "current": "Starting...", "current_phase": "starting", "results": [], "error": None}

    threading.Thread(
        target=run_grading,
        args=(essays, task1_topic, task2_topic, has_image, image_b64, xlsx_path, session_name, include_feedback),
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

@app.route("/history")
def get_history():
    return jsonify(load_history())

@app.route("/lm_test")
def lm_test():
    try:
        resp = send_to_lm_studio("Reply with the single word: OK")
        return jsonify({"result": resp})
    except Exception as e:
        return jsonify({"result": f"ERROR: {e}"})

@app.route("/settings")
def get_settings():
    return jsonify(settings)

@app.route("/settings", methods=["POST"])
def update_settings():
    global settings
    new_settings = request.get_json()
    if new_settings:
        settings = new_settings
        # Save to file
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(settings, f, ensure_ascii=False, indent=2)
        return jsonify({"success": True})
    return jsonify({"error": "Invalid settings"}), 400

if __name__ == "__main__":
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    app.run(debug=True, port=5050, use_reloader=False)