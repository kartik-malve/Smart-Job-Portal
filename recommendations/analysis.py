"""Resume analysis: completeness, detected skills, missing skills for a job, suggestions."""
from .engine import candidate_context, compute_match, text_similarities
from .skills import normalize_set

SECTIONS = [("email", "Email address"), ("phone", "Phone number"), ("education", "Education"),
            ("skills", "Skills"), ("experience", "Work experience"), ("projects", "Projects"),
            ("certifications", "Certifications")]

def analyze_resume(resume, profile, job=None):
    data = resume.parsed_data or {}
    present = {k: bool(data.get(k)) for k, _ in SECTIONS}
    completeness = round(100 * sum(present.values()) / len(SECTIONS))
    suggestions = [f"Add a {label.lower()} section." for k, label in SECTIONS if not present[k]]
    if len(data.get("skills", [])) < 5:
        suggestions.append("List at least 5 relevant technical skills.")
    if len((resume.raw_text or "").split()) < 150:
        suggestions.append("Your resume is very short; describe your projects and responsibilities in more detail.")
    result = {"detected_skills": data.get("skills", []), "completeness": completeness,
              "present": present, "suggestions": suggestions, "job": job}
    if job is not None:
        ctx = candidate_context(profile, None)
        ctx["skills"] = normalize_set(data.get("skills", [])) | normalize_set(profile.skills)
        ctx["text"] = (resume.raw_text or "") + " " + profile.text_blob()
        cos = text_similarities(ctx["text"], [job.text_blob()])[0]
        m = compute_match(ctx, job, cos)
        wanted = normalize_set(job.required_skills) | normalize_set(job.preferred_skills)
        lines = (data.get("experience", []) + data.get("projects", []))
        result["relevant_experience"] = [l for l in lines if any(s in l.lower() for s in wanted)][:8]
        result["match"] = m
        if m["missing"]:
            result["suggestions"].append("Add evidence of: " + ", ".join(m["missing"]) + " (only if you genuinely have these skills).")
    return result