from django.apps import AppConfig

class CoreConfig(AppConfig):
    name = "core"

    def ready(self):
        from .mongo import connect_db
        connect_db()
