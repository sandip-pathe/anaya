import os

headers = {"Authorization": f"Bearer {token}"}
response = client.get(url, headers=headers)
