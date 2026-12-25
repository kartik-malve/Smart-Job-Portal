from django.core.management.base import BaseCommand
from core.mongo import check_connection, ensure_all_indexes

class Command(BaseCommand):
    help = "Verify MongoDB connectivity and create all indexes."
    def handle(self, *args, **opts):
        ok, msg = check_connection()
        self.stdout.write(msg)
        if not ok:
            raise SystemExit(1)
        ensure_all_indexes()
        self.stdout.write(self.style.SUCCESS("All indexes ensured."))
