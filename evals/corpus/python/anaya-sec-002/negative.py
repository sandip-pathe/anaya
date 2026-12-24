import os

password = os.getenv("DB_PASSWORD")
hashed = hash_password(form.password)
