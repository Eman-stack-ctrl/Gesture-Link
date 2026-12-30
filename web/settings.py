import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# For local use on our own laptop only
SECRET_KEY = "student-project-key"
DEBUG = True
ALLOWED_HOSTS = ["127.0.0.1", "localhost"]
ROOT_URLCONF = "urls"
TEMPLATES = [{"BACKEND": "django.template.backends.django.DjangoTemplates",
              "DIRS": [os.path.join(BASE_DIR, "templates")]}]
