"""Skill vocabulary + alias normalisation shared by the resume parser and the matcher."""
import re

ALIASES = {
    "js": "javascript", "es6": "javascript", "ecmascript": "javascript", "ts": "typescript",
    "reactjs": "react", "react.js": "react", "node": "node.js", "nodejs": "node.js",
    "express": "express.js", "expressjs": "express.js", "vue": "vue.js", "vuejs": "vue.js",
    "angularjs": "angular", "mongo": "mongodb", "mongo db": "mongodb", "postgres": "postgresql",
    "mysql server": "mysql", "restful api": "rest api", "restful apis": "rest api", "rest apis": "rest api",
    "rest": "rest api", "api": "rest api", "apis": "rest api", "ml": "machine learning",
    "dl": "deep learning", "nlp": "natural language processing", "py": "python", "python3": "python",
    "sklearn": "scikit-learn", "scikit learn": "scikit-learn", "html5": "html", "css3": "css",
    "k8s": "kubernetes", "amazon web services": "aws", "ci/cd": "ci/cd", "cicd": "ci/cd",
    "tailwindcss": "tailwind css", "bootstrap5": "bootstrap", "ms excel": "excel", "powerbi": "power bi",
    "golang": "go", "c sharp": "c#", "cpp": "c++", "dotnet": ".net", "dot net": ".net",
}

VOCAB = [
    "python", "java", "javascript", "typescript", "c", "c++", "c#", "go", "rust", "php", "ruby", "kotlin",
    "swift", "dart", "r", "sql", "html", "css", "bootstrap", "tailwind css", "sass", "jquery", "ajax",
    "react", "angular", "vue.js", "next.js", "node.js", "express.js", "django", "flask", "fastapi",
    "spring boot", "laravel", ".net", "asp.net", "flutter", "react native", "android", "ios",
    "rest api", "graphql", "microservices", "mongodb", "mysql", "postgresql", "sqlite", "redis",
    "oracle", "firebase", "elasticsearch", "pandas", "numpy", "scikit-learn", "tensorflow", "keras",
    "pytorch", "machine learning", "deep learning", "natural language processing", "computer vision",
    "data analysis", "data visualization", "data science", "statistics", "power bi", "tableau", "excel",
    "matplotlib", "seaborn", "spark", "hadoop", "etl", "aws", "azure", "gcp", "docker", "kubernetes",
    "jenkins", "ci/cd", "terraform", "linux", "git", "github", "bash", "nginx", "devops", "selenium",
    "junit", "pytest", "testing", "manual testing", "automation testing", "cybersecurity",
    "networking", "agile", "scrum", "jira", "figma", "ui/ux", "photoshop", "seo", "digital marketing",
    "content writing", "communication", "leadership", "teamwork", "problem solving",
    "project management", "data structures", "algorithms", "oop", "system design", "chart.js",
]
VOCAB_SET = set(VOCAB)

def normalize_skill(s):
    s = re.sub(r"\s+", " ", (s or "").strip().lower())
    return ALIASES.get(s, s)

def normalize_set(skills):
    return {normalize_skill(s) for s in skills if s and s.strip()}

def _pattern(skill):
    return re.compile(r"(?<![A-Za-z0-9+#.])" + re.escape(skill) + r"(?![A-Za-z0-9+#])", re.I)

_PATTERNS = {s: _pattern(s) for s in VOCAB}
_ALIAS_PATTERNS = {a: (_pattern(a), c) for a, c in ALIASES.items()
                   if len(a) > 3 and a not in ("rest", "node", "api", "apis")}

def find_skills(text):
    """Return only skills that literally appear in the text (nothing is invented)."""
    found = set()
    for skill, pat in _PATTERNS.items():
        if len(skill) == 1:
            # single-letter skills (C, R) are too ambiguous: need an explicit skills-style mention
            if re.search(r"(?:^|[,:;•\n|/ ])\s*" + re.escape(skill) + r"\s*(?:[,;|•\n]|$)", text, re.I | re.M):
                found.add(skill)
        elif pat.search(text):
            found.add(skill)
    for alias, (pat, canon) in _ALIAS_PATTERNS.items():
        if pat.search(text):
            found.add(canon)
    return sorted(found)
