from flask import Flask, render_template, request, jsonify
import subprocess
import datetime
import json
import os

app = Flask(__name__)
DATA_FILE = "entries.json"

# ─── Load & Save Entries ───────────────────────────
def load_entries():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []

def save_entries(entries):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(entries, f, indent=2, ensure_ascii=False)

# ─── Reflection (Simplified Prompt) ────────────────
def get_reflection(entry_text):
    prompt = f"Say something nice about this: {entry_text}"
    try:
        result = subprocess.run(
            ["ollama", "run", "tinyllama"],
            input=prompt,
            text=True,
            capture_output=True,
            encoding='utf-8',
            errors='replace'
        )
        return result.stdout.strip()
    except Exception as e:
        return f"[Reflecta Error]: {str(e)}"

# ─── Mood Detection ────────────────────────────────
def get_mood(entry_text):
    prompt = (
        "You are a mood detector. Based on the user's journal entry, return only a single word "
        "(e.g., happy, sad, anxious, angry, hopeful). No explanation."
        f"\n\nJournal Entry:\n{entry_text}"
    )
    try:
        result = subprocess.run(
            ["ollama", "run", "tinyllama"],
            input=prompt,
            text=True,
            capture_output=True,
            encoding='utf-8',
            errors='replace'
        )
        output = result.stdout.strip().lower()
        mood = output.split()[-1] if output else "Again"
        return mood if mood.isalpha() else "Server timeout"
    except Exception as e:
        return "unknown"

# ─── Routes ────────────────────────────────────────

@app.route("/")
def index():
    entries = load_entries()
    return render_template("index.html", entries=entries)

@app.route("/reflect", methods=["POST"])
def reflect():
    data = request.get_json(force=True)
    entry_text = data.get("entry", "").strip()

    if not entry_text:
        return jsonify({"reply": "[Reflecta Error]: Empty journal entry.", "mood": "unknown"}), 400

    date_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    reflection = get_reflection(entry_text)
    mood = get_mood(entry_text)

    new_entry = {
        "date": date_str,
        "text": entry_text,
        "reflection": reflection,
        "mood": mood
    }

    entries = load_entries()
    entries.insert(0, new_entry)
    save_entries(entries)

    return jsonify({"reply": reflection, "mood": mood})

@app.route("/clear", methods=["POST"])
def clear_entries():
    save_entries([])
    return jsonify({"status": "cleared"})

if __name__ == "__main__":
    app.run(debug=True)
