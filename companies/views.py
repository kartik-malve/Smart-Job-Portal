from django.contrib import messages
from django.shortcuts import redirect, render
from core.decorators import role_required
from core.utils import store_upload
from recruiters.models import RecruiterProfile
from .forms import CompanyForm
from .models import Company

@role_required("recruiter")
def company_edit(request):
    rp = RecruiterProfile.objects(user=request.portal_user).first()
    company = rp.company
    if company is None:
        company = Company(name=rp.full_name + "'s Company", created_by=request.portal_user)
    fields = ["name", "industry", "description", "website", "location", "contact_email", "size"]
    form = CompanyForm(request.POST or None, request.FILES or None, initial={f: getattr(company, f) for f in fields})
    if request.method == "POST" and form.is_valid():
        c = form.cleaned_data
        for f in fields:
            setattr(company, f, c[f])
        if c.get("logo"):
            company.logo = store_upload(c["logo"], "companies", form.logo_ext)
        company.save()
        rp.company = company; rp.save()
        messages.success(request, "Company profile saved.")
        return redirect("companies:edit")
    return render(request, "companies/form.html", {"form": form, "company": company})
