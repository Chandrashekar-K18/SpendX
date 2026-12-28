import os

from django.core.asgi import get_asgi_application

# ASGI is the entry point for asynchronous servers such as Daphne or Uvicorn.
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
application = get_asgi_application()
