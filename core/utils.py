import os, re, uuid
from bson import ObjectId
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.http import Http404

def get_or_404(model, pk, **filters):
    if not ObjectId.is_valid(str(pk)):
        raise Http404("Invalid id")
    obj = model.objects(id=pk, **filters).first()
    if obj is None:
        raise Http404(f"{model.__name__} not found")
    return obj

def paginate(request, queryset, per_page=9):
    return Paginator(queryset, per_page).get_page(request.GET.get("page"))

def parse_list(text, sep=r"[,\n;]"):
    """'Python, django\nMongoDB' -> ['python', 'django', 'mongodb'] (lower-cased, de-duplicated)."""
    seen, out = set(), []
    for item in re.split(sep, text or ""):
        item = item.strip().lower()
        if item and item not in seen:
            seen.add(item); out.append(item[:60])
    return out

def parse_lines(text):
    return [l.strip() for l in (text or "").splitlines() if l.strip()]

# ---------------- upload validation ----------------
RESUME_EXT = {"pdf": b"%PDF", "docx": b"PK"}
IMAGE_EXT = {"jpg", "jpeg", "png", "webp"}

def _ext(name):
    return os.path.splitext(name)[1].lower().lstrip(".")

def validate_resume_file(f):
    ext = _ext(f.name)
    if ext not in RESUME_EXT:
        raise ValidationError("Only PDF and DOCX resumes are allowed.")
    if f.size > settings.MAX_RESUME_MB * 1024 * 1024:
        raise ValidationError(f"Resume must be smaller than {settings.MAX_RESUME_MB} MB.")
    head = f.read(4); f.seek(0)
    if not head.startswith(RESUME_EXT[ext]):
        raise ValidationError("File content does not match its extension.")
    return ext

def validate_image_file(f):
    from PIL import Image
    ext = _ext(f.name)
    if ext not in IMAGE_EXT:
        raise ValidationError("Only JPG, PNG or WEBP images are allowed.")
    if f.size > settings.MAX_IMAGE_MB * 1024 * 1024:
        raise ValidationError(f"Image must be smaller than {settings.MAX_IMAGE_MB} MB.")
    try:
        Image.open(f).verify()
    except Exception:
        raise ValidationError("Invalid or corrupted image file.")
    f.seek(0)
    return ext

def store_upload(f, subdir, ext):
    """Save to MEDIA_ROOT/<subdir>/<random>.<ext>; original filename is never used on disk."""
    folder = os.path.join(settings.MEDIA_ROOT, subdir)
    os.makedirs(folder, exist_ok=True)
    name = f"{uuid.uuid4().hex}.{ext}"
    with open(os.path.join(folder, name), "wb") as out:
        for chunk in f.chunks():
            out.write(chunk)
    return f"{subdir}/{name}"
