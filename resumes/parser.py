"""Resume text extraction (PyMuPDF for PDF, python-docx for DOCX) and rule-based field parsing.
The parser only reports what literally appears in the document; the candidate verifies it afterwards."""
import re
from recommendations.skills import find_skills

def extract_text(path, file_type):
    if file_type == "pdf":
        try:
            import pymupdf as fitz
        except ImportError:
            import fitz
        with fitz.open(path) as doc:
            return "\n".join(page.get_text() for page in doc)
    import docx
    d = docx.Document(path)
    parts = [p.text for p in d.paragraphs]
    for t in d.tables:
        for row in t.rows:
            parts.append(" | ".join(c.text for c in row.cells))
    return "\n".join(parts)

HEADINGS = {
    "education": ["education", "academic", "qualification", "academics", "educational qualification"],
    "skills": ["skills", "technical skills", "key skills", "core competencies", "technologies"],
    "experience": ["experience", "work experience", "employment", "work history", "internship", "internships", "professional experience"],
    "projects": ["projects", "academic projects", "personal projects"],
    "certifications": ["certifications", "certificates", "courses", "licenses", "certification"],
    "other": ["summary", "objective", "career objective", "profile", "achievements", "hobbies",
              "interests", "declaration", "references", "languages", "personal details", "personal information"],
}
HEAD_LOOKUP = {w: sec for sec, words in HEADINGS.items() for w in words}
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"(?<!\d)(\+?\d[\d\s\-()]{8,16}\d)(?!\d)")
DEGREE_RE = re.compile(r"\b(b\.?tech|m\.?tech|bca|mca|b\.?sc|m\.?sc|b\.?e|m\.?e|mba|bachelor|master|diploma|ph\.?d|b\.?com|12th|10th)\b", re.I)

def _heading(line):
    key = re.sub(r"[^a-z ]", "", line.lower()).strip()
    return HEAD_LOOKUP.get(key) if len(line) < 45 else None

def split_sections(text):
    sections, cur = {}, "header"
    for raw in text.splitlines():
        line = raw.strip().strip("•-*▪●· \t")
        if not line:
            continue
        h = _heading(line)
        if h:
            cur = h; sections.setdefault(cur, []); continue
        sections.setdefault(cur, []).append(line)
    return sections

def _name(text):
    for line in [l.strip() for l in text.splitlines() if l.strip()][:8]:
        if "@" in line or re.search(r"\d", line) or re.search(r"resume|curriculum|vitae", line, re.I):
            continue
        words = line.split()
        if 2 <= len(words) <= 4 and all(re.fullmatch(r"[A-Za-z.\-']+", w) for w in words):
            return line.title() if line.isupper() else line
    return ""

def _phone(text):
    for m in PHONE_RE.finditer(text):
        digits = re.sub(r"\D", "", m.group(1))
        if 10 <= len(digits) <= 13:
            return m.group(1).strip()
    return ""

def parse_resume(text):
    sec = split_sections(text)
    edu = sec.get("education", []) or [l for l in text.splitlines() if DEGREE_RE.search(l)][:5]
    skills = set(find_skills(text))
    for line in sec.get("skills", []):
        line = line.split(":", 1)[-1]
        for item in re.split(r"[,|;/]", line):
            item = item.strip().lower()
            if item and len(item) <= 30 and len(item.split()) <= 3:
                skills.add(item)
    email = EMAIL_RE.search(text)
    return {"name": _name(text), "email": email.group(0) if email else "", "phone": _phone(text),
            "education": edu[:8], "skills": sorted(skills),
            "experience": sec.get("experience", [])[:20], "projects": sec.get("projects", [])[:20],
            "certifications": sec.get("certifications", [])[:15]}
