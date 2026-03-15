import os
import json
import re
from dotenv import load_dotenv

load_dotenv()

AI_PROVIDER = os.getenv("AI_PROVIDER", "openai").lower()

if AI_PROVIDER == "openai":
    from groq import Groq
    _client = Groq(api_key=os.getenv("OPENAI_API_KEY"))
else:
    raise ValueError(f"Unknown AI_PROVIDER: {AI_PROVIDER}")


JOB_ROLES = {
    "Java Developer": {
        "icon": "☕",
        "skills": ["OOP", "Spring Boot", "JVM", "multithreading", "design patterns", "REST APIs"],
        "difficulty": "technical"
    },
    "Python Developer": {
        "icon": "🐍",
        "skills": ["Python", "FastAPI/Django", "async", "decorators", "data structures", "testing"],
        "difficulty": "technical"
    },
    "Data Analyst": {
        "icon": "📊",
        "skills": ["SQL", "pandas", "data visualization", "statistics", "Excel", "Tableau"],
        "difficulty": "mixed"
    },
    "Data Scientist": {
        "icon": "🤖",
        "skills": ["ML algorithms", "Python", "model evaluation", "feature engineering", "deep learning"],
        "difficulty": "technical"
    },
    "Frontend Developer": {
        "icon": "🎨",
        "skills": ["React/Vue", "JavaScript", "CSS", "responsive design", "performance", "accessibility"],
        "difficulty": "technical"
    },
    "DevOps Engineer": {
        "icon": "⚙️",
        "skills": ["Docker", "Kubernetes", "CI/CD", "Linux", "AWS/GCP", "monitoring"],
        "difficulty": "technical"
    },
    "HR Coordinator": {
        "icon": "👥",
        "skills": ["recruitment", "employee relations", "HRIS", "compliance", "onboarding", "communication"],
        "difficulty": "behavioral"
    },
    "Product Manager": {
        "icon": "📋",
        "skills": ["roadmapping", "stakeholder management", "agile", "metrics", "user research", "prioritization"],
        "difficulty": "behavioral"
    },
}


def _call_ai(prompt: str, system: str = "") -> str:
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    resp = _client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=messages,
        temperature=0.7,
        max_tokens=1500
    )
    return resp.choices[0].message.content


def generate_questions(job_role: str, num_questions: int = 5, previous_questions: list = None) -> list:
    role_info = JOB_ROLES.get(job_role, {"skills": [], "difficulty": "mixed"})
    skills_str = ", ".join(role_info["skills"])
    prev_q_str = ""
    if previous_questions:
        prev_q_str = "\n\nDO NOT repeat these questions:\n" + "\n".join(f"- {q}" for q in previous_questions)

    system = "You are a senior technical recruiter with 15 years of experience. Generate realistic interview questions."

    prompt = f"""Generate exactly {num_questions} interview questions for a {job_role} position.
Key skills to cover: {skills_str}
Requirements:
- Mix of technical and behavioral questions
- Vary difficulty: 2 easy, 2 medium, 1 hard
- Include at least one scenario-based question
{prev_q_str}

Return ONLY a JSON array of strings, no markdown, no explanation:
["Question 1", "Question 2", "Question 3", "Question 4", "Question 5"]"""

    response = _call_ai(prompt, system)

    try:
        clean = re.sub(r"```json\s*|\s*```", "", response).strip()
        questions = json.loads(clean)
        if isinstance(questions, list):
            return questions[:num_questions]
    except json.JSONDecodeError:
        pass

    lines = [l.strip().strip('"').strip("'") for l in response.split("\n") if "?" in l]
    if lines:
        return lines[:num_questions]

    return [f"Tell me about your experience with {s}?" for s in role_info["skills"][:num_questions]]


def evaluate_answer(job_role: str, question: str, answer: str) -> dict:
    if not answer or len(answer.strip()) < 10:
        return {
            "overall_score": 1,
            "communication_score": 1,
            "technical_score": 1,
            "strengths": ["Attempted to answer"],
            "improvements": ["Answer was too short", "Please provide more detail"],
            "suggested_answer": "A complete answer would explain your approach with a specific example.",
            "communication_feedback": "Your response was too brief to evaluate effectively."
        }

    system = "You are a professional technical interviewer. Evaluate interview answers objectively. Always return valid JSON only."

    prompt = f"""Evaluate this interview response for a {job_role} position.

Question: {question}

Candidate Answer: {answer}

Return ONLY valid JSON with this exact structure:
{{
  "overall_score": <integer 1-10>,
  "communication_score": <integer 1-10>,
  "technical_score": <integer 1-10>,
  "strengths": ["strength 1", "strength 2", "strength 3"],
  "improvements": ["improvement 1", "improvement 2"],
  "suggested_answer": "<a 3-5 sentence model answer>",
  "communication_feedback": "<1-2 sentences on clarity and delivery>"
}}"""

    response = _call_ai(prompt, system)

    try:
        clean = re.sub(r"```json\s*|\s*```", "", response).strip()
        result = json.loads(clean)
        for key in ["overall_score", "communication_score", "technical_score"]:
            result[key] = max(1, min(10, int(result.get(key, 5))))
        return result
    except (json.JSONDecodeError, ValueError):
        score_match = re.search(r"(\d+)\s*/\s*10", response)
        score = int(score_match.group(1)) if score_match else 5
        return {
            "overall_score": score,
            "communication_score": score,
            "technical_score": score,
            "strengths": ["Provided a response"],
            "improvements": ["Needs more structure", "Add specific examples"],
            "suggested_answer": "Use the STAR method: Situation, Task, Action, Result.",
            "communication_feedback": "Work on structuring your answers clearly."
        }


def generate_summary(job_role: str, qa_pairs: list) -> dict:
    qa_text = "\n\n".join([
        f"Q{i+1}: {pair['question']}\nA: {pair['answer']}\nScore: {pair['score']}/10"
        for i, pair in enumerate(qa_pairs)
    ])

    avg_score = sum(p["score"] for p in qa_pairs) / len(qa_pairs) if qa_pairs else 0

    system = "You are a senior hiring manager providing final interview feedback. Be specific and actionable."

    prompt = f"""Review this complete mock interview for a {job_role} position.

{qa_text}

Average Score: {avg_score:.1f}/10

Return ONLY valid JSON:
{{
  "overall_feedback": "<3-4 sentences summarizing overall performance>",
  "topics_to_study": ["topic 1", "topic 2", "topic 3", "topic 4", "topic 5"],
  "readiness_level": "<one of: Not Ready | Needs Work | Almost Ready | Interview Ready | Exceptional>",
  "key_strength": "<biggest strength observed>",
  "priority_improvement": "<most important thing to work on>"
}}"""

    response = _call_ai(prompt, system)

    try:
        clean = re.sub(r"```json\s*|\s*```", "", response).strip()
        result = json.loads(clean)
        result["average_score"] = round(avg_score, 1)
        result["total_questions"] = len(qa_pairs)
        return result
    except json.JSONDecodeError:
        readiness = "Needs Work" if avg_score < 6 else "Almost Ready" if avg_score < 8 else "Interview Ready"
        return {
            "overall_feedback": f"You completed the interview with an average score of {avg_score:.1f}/10.",
            "topics_to_study": JOB_ROLES.get(job_role, {}).get("skills", [])[:5],
            "readiness_level": readiness,
            "key_strength": "Persistence in completing the interview",
            "priority_improvement": "Study the core technical concepts for this role",
            "average_score": round(avg_score, 1),
            "total_questions": len(qa_pairs)
        }