"""Local recommendation engine: TF-IDF + cosine similarity + skills/experience/education matching.

score = 100 * (0.30*text_similarity + 0.40*skill_match + 0.15*experience_match + 0.15*education_match)
All components are computed from real data; nothing is random.
"""
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from .skills import normalize_set, normalize_skill

W_TEXT, W_SKILL, W_EXP, W_EDU = 0.30, 0.40, 0.15, 0.15
COSINE_CAP = 0.40   # cosine >= 0.40 on short career text is treated as a full text match

EDU_KEYWORDS = [
    (4, ["phd", "ph.d", "doctorate"]),
    (3, ["master", "mca", "m.tech", "mtech", "m.sc", "msc", "mba", "m.e", "m.s.", "pg ", "post graduate", "postgraduate"]),
    (2, ["bachelor", "b.tech", "btech", "b.e", "bca", "b.sc", "bsc", "bcom", "b.com", "graduate", "degree", "b.a"]),
    (1, ["diploma", "12th", "higher secondary", "hsc"]),
]
LEVEL_NAMES = {0: "not specified", 1: "diploma", 2: "bachelor's", 3: "master's", 4: "doctorate"}

def education_level(text):
    t = (text or "").lower()
    for lvl, words in EDU_KEYWORDS:
        if any(w in t for w in words):
            return lvl
    return 0

def candidate_context(profile, resume=None):
    """Combine profile (+ a verified resume, if any) into matching inputs."""
    skills = normalize_set(profile.skills)
    text = profile.text_blob()
    edu_text = " ".join([profile.highest_education or ""] + [
        f"{e.get('degree', '')}" for e in profile.education])
    if resume is not None and resume.verified:
        skills |= normalize_set(resume.parsed_data.get("skills", []))
        text += " " + (resume.raw_text or "")
        edu_text += " " + " ".join(resume.parsed_data.get("education", []))
    return {"skills": skills, "text": text, "years": profile.experience_years or 0,
            "edu_level": education_level(edu_text)}

def text_similarities(candidate_text, job_texts):
    """One TF-IDF fit over [candidate] + jobs; returns cosine similarity per job."""
    if not job_texts or not candidate_text.strip():
        return [0.0] * len(job_texts)
    try:
        vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
        m = vec.fit_transform([candidate_text] + job_texts)
        return list(cosine_similarity(m[0], m[1:])[0])
    except ValueError:      # empty vocabulary
        return [0.0] * len(job_texts)

def compute_match(ctx, job, cosine=0.0):
    req = normalize_set(job.required_skills)
    pref = normalize_set(job.preferred_skills)
    cskills = ctx["skills"]
    m_req, x_req = sorted(req & cskills), sorted(req - cskills)
    m_pref, x_pref = sorted(pref & cskills), sorted(pref - cskills)

    text_c = min(max(cosine, 0) / COSINE_CAP, 1.0)
    denom = len(req) + 0.5 * len(pref)
    skill_c = (len(m_req) + 0.5 * len(m_pref)) / denom if denom else text_c

    need = job.experience_min or 0
    exp_c = 1.0 if need == 0 or ctx["years"] >= need else ctx["years"] / need

    req_level = education_level(job.qualification)
    if req_level == 0:
        edu_c = 1.0
    elif ctx["edu_level"] == 0:
        edu_c = 0.5          # unknown education: neutral, and we say so in the explanation
    else:
        edu_c = 1.0 if ctx["edu_level"] >= req_level else ctx["edu_level"] / req_level

    score = round(100 * (W_TEXT * text_c + W_SKILL * skill_c + W_EXP * exp_c + W_EDU * edu_c), 1)

    reasons = []
    if req:
        reasons.append(f"You match {len(m_req)} of {len(req)} required skills" + (f" ({', '.join(m_req)})" if m_req else "") + ".")
    if m_pref:
        reasons.append(f"You also have preferred skills: {', '.join(m_pref)}.")
    if need:
        reasons.append(f"The job asks for {need}+ years; your profile lists {ctx['years']:g}.")
    if req_level and ctx["edu_level"] == 0:
        reasons.append("Education level is not specified in your profile, so it was scored neutrally.")
    elif req_level:
        reasons.append(f"Education: job needs {LEVEL_NAMES[req_level]}, you have {LEVEL_NAMES[ctx['edu_level']]}.")
    reasons.append(f"Profile-to-job text similarity is {round(cosine * 100)}%.")
    learn = [f"Learn {s}: complete a short tutorial and build a small project using it." for s in x_req]
    learn += [f"Nice to have: {s}." for s in x_pref]

    return {"score": score, "matching": m_req, "missing": x_req, "matching_preferred": m_pref,
            "missing_preferred": x_pref, "learning": learn, "explanation": " ".join(reasons),
            "components": {"text": round(text_c * 100), "skills": round(skill_c * 100),
                           "experience": round(exp_c * 100), "education": round(edu_c * 100)}}

def match_one(profile, job, resume=None):
    ctx = candidate_context(profile, resume)
    cos = text_similarities(ctx["text"], [job.text_blob()])[0]
    return compute_match(ctx, job, cos)

def rank_jobs(profile, jobs, resume=None, min_score=0):
    jobs = list(jobs)
    ctx = candidate_context(profile, resume)
    sims = text_similarities(ctx["text"], [j.text_blob() for j in jobs])
    out = [(j, compute_match(ctx, j, s)) for j, s in zip(jobs, sims)]
    out = [x for x in out if x[1]["score"] >= min_score]
    return sorted(out, key=lambda x: x[1]["score"], reverse=True)
