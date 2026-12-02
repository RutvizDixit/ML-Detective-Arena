import json
import os
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler

MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
VALID_LEVELS = {"Easy", "Medium", "Hard"}
VALID_TYPES = [
    "Supervised Learning",
    "Unsupervised Learning",
    "Reinforcement Learning",
]


def make_prompt(level):
    return f"""Create exactly 6 educational multiple-choice questions for an engineering college Machine Learning activity.
Difficulty: {level}
Topic: Supervised Learning, Unsupervised Learning, Reinforcement Learning.
Requirements:
- Exactly 2 questions from each learning type.
- Use realistic, unambiguous real-world scenarios.
- Each question must have exactly 3 answer choices, in this exact order: {json.dumps(VALID_TYPES)}.
- The correct answer must be index 0, 1 or 2 and match the question's type.
- Give a short, scientifically correct explanation.
- Do not confuse clustering with supervised classification.
Return only JSON in this structure:
{{"questions":[{{"title":"SHORT CASE TITLE","scenario":"Scenario text","options":{json.dumps(VALID_TYPES)},"answer":0,"type":"Supervised Learning","explanation":"Short explanation"}}]}}"""


def valid_questions(questions):
    if not isinstance(questions, list) or len(questions) != 6:
        return False
    counts = {kind: 0 for kind in VALID_TYPES}
    for q in questions:
        if not isinstance(q, dict):
            return False
        if not all(k in q for k in ("title", "scenario", "options", "answer", "type", "explanation")):
            return False
        if not all(isinstance(q[k], str) and q[k].strip() for k in ("title", "scenario", "type", "explanation")):
            return False
        if q["type"] not in VALID_TYPES or q["options"] != VALID_TYPES:
            return False
        if type(q["answer"]) is not int or q["answer"] not in (0, 1, 2):
            return False
        if q["options"][q["answer"]] != q["type"]:
            return False
        counts[q["type"]] += 1
    return all(counts[kind] == 2 for kind in VALID_TYPES)


class handler(BaseHTTPRequestHandler):
    def _send(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path.rstrip("/") != "/api/generate":
            return self._send(404, {"error": "Not found"})

        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            return self._send(503, {"error": "Gemini is not configured on the server"})

        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 4096:
                return self._send(413, {"error": "Invalid request size"})
            request_data = json.loads(self.rfile.read(length).decode("utf-8"))
            level = request_data.get("level")
            if level not in VALID_LEVELS:
                return self._send(400, {"error": "Invalid difficulty"})

            payload = {
                "contents": [{"parts": [{"text": make_prompt(level)}]}],
                "generationConfig": {
                    "responseMimeType": "application/json",
                    "temperature": 0.5,
                },
            }
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=35) as response:
                result = json.loads(response.read().decode("utf-8"))

            generated_text = result["candidates"][0]["content"]["parts"][0]["text"]
            generated = json.loads(generated_text).get("questions")
            if not valid_questions(generated):
                return self._send(502, {"error": "Gemini returned an invalid question set"})
            return self._send(200, {"questions": generated})

        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")[:500]
            print("Gemini HTTP error:", error.code, detail)
            return self._send(502, {"error": "Gemini request failed"})
        except Exception as error:
            print("Question generation error:", repr(error))
            return self._send(502, {"error": "Could not generate questions"})
