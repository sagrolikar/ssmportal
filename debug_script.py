# Small diagnostic script to identify authentication issues
import requests

print("Trying to access class report...")
url = "http://localhost:5000/api/reports/class?standard=5&division=A"
response = requests.get(url)

print("Response status code:", response.status_code)
print("Response headers:", response.headers)
print("Response content:", response.text)