from django.urls import include, path

handler403 = "core.views.error_403"
handler404 = "core.views.error_404"
handler500 = "core.views.error_500"

urlpatterns = [
    path("", include("core.urls")),
    path("accounts/", include("accounts.urls")),
    path("candidate/", include("candidates.urls")),
    path("recruiter/", include("recruiters.urls")),
    path("companies/", include("companies.urls")),
    path("jobs/", include("jobs.urls")),
    path("resumes/", include("resumes.urls")),
    path("recommendations/", include("recommendations.urls")),
    path("applications/", include("applications.urls")),
    path("interviews/", include("interviews.urls")),
    path("notifications/", include("notifications.urls")),
    path("analytics/", include("analytics.urls")),
    path("portal-admin/", include("adminpanel.urls")),
]
