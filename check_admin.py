import os
import sys
sys.path.insert(0, '/home/delll/Projects/djangoProject')
os.environ['DJANGO_SETTINGS_MODULE'] = 'project.settings'

import django
django.setup()

from django.test import Client
from django.contrib.auth import get_user_model

u = get_user_model().objects.get(username='ocpcps')
c = Client(raise_request_exception=False)
c.force_login(u)
r = c.get('/admin/financial/accountspayable/1/change/', HTTP_HOST='localhost')
html = r.content.decode()

# Print first 2000 chars for analysis
print("=== HTML length:", len(html))
print("\n=== First 2000 chars ===")
print(html[:2000])

# Check for specific patterns
print("\n\n=== Checks ===")
print("Contains 'file':", 'file' in html)
print("Contains 'já anexos':", 'já anexos' in html)
print("Contains 'Anexos':", 'Anexos' in html)
print("Contains 'help_text':", 'help_text' in html.lower())

# Find all input elements
import re
inputs = re.findall(r'<input[^>]+>', html)
print("\n=== Total input elements:", len(inputs))
for i, inp in enumerate(inputs[:10]):
    print(f"Input {i}:", inp[:150])

# Check for file input specifically
file_inputs = re.findall(r'<input[^>]*name=["\']file["\'][^>]*>', html)
print("\n=== File inputs:", len(file_inputs))
for fi in file_inputs:
    print("File input:", fi[:150])

# Check for the form fields
print("\n=== Looking for file field in form ===")
if 'id_file' in html:
    print("Found id_file in HTML")
if 'name="file"' in html or 'name="file"' in html.lower():
    print("Found name=file in HTML")
else:
    print("name=file NOT found in HTML")
