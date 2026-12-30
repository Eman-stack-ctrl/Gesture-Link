import os
import sys

# Let Django import files from this folder and the main project folder
web_folder = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.dirname(web_folder))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "settings")

from django.core.management import execute_from_command_line

execute_from_command_line(sys.argv)
