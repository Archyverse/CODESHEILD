"""Educational corrected patterns. Review production requirements separately."""
from flask import Flask, request, jsonify
import os
import sqlite3

app = Flask(__name__)
API_KEY = os.environ.get("API_KEY")

@app.get("/user")
def user():
    user_id = request.args.get("id", type=int)
    with sqlite3.connect("users.db") as connection:
        cursor = connection.cursor()
        cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        return jsonify(cursor.fetchall())

# User-controlled command execution was removed entirely.
app.run(debug=False)
