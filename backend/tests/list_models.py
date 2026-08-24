import urllib.request, json, os

from dotenv import load_dotenv
load_dotenv(".env")

api_key = os.environ.get("GEMINI_API_KEY")
url = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}"
req = urllib.request.Request(url)
with urllib.request.urlopen(req) as response:
    data = json.loads(response.read().decode('utf-8'))
    print("Models:")
    for m in data.get('models', []):
        print(m['name'])
