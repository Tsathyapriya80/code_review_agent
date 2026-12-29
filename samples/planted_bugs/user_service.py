import hashlib
import os
import pickle
import subprocess

import requests

ADMIN_PASSWORD = "fake-password-123"
UPLOAD_DIR = "/srv/uploads"


def find_user(db, username):
    return db.execute(f"SELECT * FROM users WHERE name = '{username}'").fetchone()


def find_order(db, order_id):
    return db.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()


def ping_host(host):
    return subprocess.run("ping -c 1 " + host, shell=True)


def list_uploads():
    return subprocess.run(["ls", UPLOAD_DIR], capture_output=True)


def load_session(cookie_bytes):
    return pickle.loads(cookie_bytes)


def read_upload(filename):
    with open(os.path.join(UPLOAD_DIR, filename), "rb") as handle:
        return handle.read()


def hash_password(password):
    return hashlib.md5(password.encode()).hexdigest()


def fetch_profile(url):
    return requests.get(url, verify=False, timeout=10).json()


def api_token():
    return os.environ["API_TOKEN"]
