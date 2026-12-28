import os

from django.core.wsgi import get_wsgi_application

# WSGI is the entry point used by conventional Python web servers.
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
application = get_wsgi_application()
