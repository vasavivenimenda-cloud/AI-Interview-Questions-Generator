import json
import os
from flask import Flask, jsonify, request
from flask_cors import CORS
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
CORS(app)

AI_API_KEY = os.getenv("AI_API_KEY", "")


def call_gemini_json(prompt: str):
    """Calls Gemini API if AI_API_KEY is configured and returns parsed JSON."""
    if not AI_API_KEY:
        return None
    try:
        from google import genai
        client = genai.Client(api_key=AI_API_KEY)
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config={"response_mime_type": "application/json"},
        )
        return json.loads(response.text)
    except Exception as exc:
        print(f"AI API error: {exc}")
        return None


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "ai_configured": bool(AI_API_KEY)})


@app.route("/api/generate-quiz", methods=["POST"])
def generate_quiz():
    data = request.get_json(silent=True) or {}
    topic = data.get("topic", "Python")
    count = min(max(int(data.get("count", 5)), 1), 15)
    difficulty = data.get("difficulty", "Medium")

    prompt = (
        f"Generate {count} multiple-choice quiz questions on '{topic}' "
        f"at '{difficulty}' difficulty. Return a JSON array of objects with keys: "
        f"'q' (string), 'opts' (array of 4 strings), 'ans' (integer 0-3), "
        f"'exp' (short explanation string), 'd' ('{difficulty}')."
    )
    ai_data = call_gemini_json(prompt)
    if isinstance(ai_data, list) and ai_data:
        return jsonify({"source": "ai", "questions": ai_data[:count]})

    return jsonify({
        "source": "fallback",
        "message": "Set AI_API_KEY in backend/.env for live AI-generated questions.",
        "questions": []
    }), 200


@app.route("/api/generate-interview", methods=["POST"])
def generate_interview():
    data = request.get_json(silent=True) or {}
    role = data.get("role", "Python Developer")
    interview_type = data.get("type", "Mixed")
    difficulty = data.get("difficulty", "Medium")
    skills = data.get("skills", [])
    count = min(max(int(data.get("count", 3)), 1), 10)

    prompt = (
        f"Generate {count} {interview_type} interview questions for a {role} "
        f"({difficulty} level) focusing on skills: {', '.join(skills) or 'core fundamentals'}. "
        f"Return a JSON array of objects with keys: 'role', 'type', 'diff', 'q', "
        f"optional 'problem' (for Coding), 'keywords' (array of 5-8 key concepts), and 'ideal' (ideal answer)."
    )
    ai_data = call_gemini_json(prompt)
    if isinstance(ai_data, list) and ai_data:
        return jsonify({"source": "ai", "questions": ai_data[:count]})

    return jsonify({"source": "fallback", "questions": []}), 200


@app.route("/api/evaluate-answer", methods=["POST"])
def evaluate_answer():
    data = request.get_json(silent=True) or {}
    question = data.get("question", "")
    ideal = data.get("ideal", "")
    answer = data.get("answer", "")

    prompt = (
        f"Evaluate this interview answer.\nQuestion: {question}\n"
        f"Reference Ideal Answer: {ideal}\nCandidate Answer: {answer}\n\n"
        f"Return JSON with keys: 'overall' (0-100 int), 'relevance' (0-100 int), "
        f"'completeness' (0-100 int), 'clarity' (0-100 int), "
        f"'matched' (list of covered points), 'missing' (list of missing points), "
        f"'feedback' (2-sentence constructive feedback)."
    )
    ai_data = call_gemini_json(prompt)
    if isinstance(ai_data, dict) and "overall" in ai_data:
        return jsonify({"source": "ai", "evaluation": ai_data})

    return jsonify({"source": "fallback", "evaluation": None}), 200


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
