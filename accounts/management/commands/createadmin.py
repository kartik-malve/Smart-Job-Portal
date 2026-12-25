import getpass
from django.core.management.base import BaseCommand
from accounts.models import User

class Command(BaseCommand):
    help = "Create an administrator account (password prompted, never stored in code)."
    def add_arguments(self, p):
        p.add_argument("--email", required=True)
        p.add_argument("--name", default="Administrator")
    def handle(self, *a, **o):
        pw = getpass.getpass("Password: ")
        if len(pw) < 8:
            self.stderr.write("Password must be at least 8 characters."); return
        u = User(email=o["email"], role="admin", full_name=o["name"], is_verified=True)
        u.set_password(pw); u.save()
        self.stdout.write(self.style.SUCCESS(f"Admin {u.email} created."))
