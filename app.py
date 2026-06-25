from flask import Flask, render_template, request, jsonify
import PyPDF2
from openai import OpenAI

app = Flask(__name__)

# Apni OpenRouter API Key yahan daalein
client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key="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",
)

FREE_MODEL = "openai/gpt-oss-20b:free"


def extract_text_from_pdf(file):
    reader = PyPDF2.PdfReader(file)
    text = ""
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            text += page_text + "\n"
    return text.strip()


def generate_summary(notes_text):
    response = client.chat.completions.create(
        model=FREE_MODEL,
        messages=[{
            "role": "user",
            "content": f"""You are an expert study assistant. Read the following notes and create a clear, well-organized summary.

Notes:
{notes_text[:5000]}

Provide a structured summary with:
- Main Topic
- Key Concepts (bullet points)
- Important Details
- Quick Review Points"""
        }]
    )
    return response.choices[0].message.content


def generate_mcqs(notes_text, num_mcqs=5):
    response = client.chat.completions.create(
        model=FREE_MODEL,
        messages=[{
            "role": "user",
            "content": f"""You are an expert teacher. Based on the following notes, create exactly {num_mcqs} multiple choice questions.

Notes:
{notes_text[:5000]}

Format EXACTLY like this for every question:
Q1: [Question text]
A) [Option A]
B) [Option B]
C) [Option C]
D) [Option D]
Answer: A

Q2: [Question text]
A) [Option A]
B) [Option B]
C) [Option C]
D) [Option D]
Answer: B

Continue for all {num_mcqs} questions. Only output the questions, nothing else."""
        }]
    )
    return parse_mcqs(response.choices[0].message.content)


def parse_mcqs(raw_text):
    mcqs = []
    lines = raw_text.strip().split('\n')
    current = {}
    options = []

    for line in lines:
        line = line.strip()
        if not line:
            continue
        if line.startswith('Q') and ':' in line:
            if current and options:
                current['options'] = options
                mcqs.append(current)
            current = {'question': line.split(':', 1)[1].strip()}
            options = []
        elif line.startswith(('A)', 'B)', 'C)', 'D)')):
            options.append(line)
        elif line.lower().startswith('answer:'):
            current['answer'] = line.split(':', 1)[1].strip()

    if current and options:
        current['options'] = options
        mcqs.append(current)

    return mcqs


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/process", methods=["POST"])
def process():
    try:
        file = request.files.get("pdf")
        num_mcqs = int(request.form.get("num_mcqs", 5))
        generate_sum = request.form.get("generate_summary", "true") == "true"
        generate_mcq = request.form.get("generate_mcqs", "true") == "true"

        if not file:
            return jsonify({"error": "Koi file upload nahi ki"}), 400

        notes = extract_text_from_pdf(file)

        if not notes:
            return jsonify({"error": "PDF se text extract nahi ho saka."}), 400

        result = {}

        if generate_sum:
            result["summary"] = generate_summary(notes)

        if generate_mcq:
            result["mcqs"] = generate_mcqs(notes, num_mcqs)

        return jsonify(result)

    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True)
