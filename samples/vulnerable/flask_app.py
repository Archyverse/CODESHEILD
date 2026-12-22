"""INTENTIONALLY VULNERABLE — educational scanner input, do not deploy or run."""
from flask import Flask, request
import sqlite3
import subprocess

app = Flask(__name__)
API_KEY = "demo_private_token_12345"

@app.get("/user")
def user():
    user_id = request.args.get("id")
    connection = sqlite3.connect("users.db")
    cursor = connection.cursor()
    query = f"SELECT * FROM users WHERE id = {user_id}"
    cursor.execute(query)
    return str(cursor.fetchall())

@app.get("/command")
def command():
    value = request.args.get("command")
    subprocess.run(value, shell=True)
    return "done"

app.run(debug=True)
