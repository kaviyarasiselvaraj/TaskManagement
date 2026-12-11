
from flask import Flask, request, jsonify, send_from_directory, session
from werkzeug.security import generate_password_hash, check_password_hash
from backend.database import get_db_connection
from datetime import date
from pathlib import Path
import os

app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

app.secret_key = os.getenv("SECRET_KEY", "taskflow_development_secret_key_change_later")


@app.route("/")
def home():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/<path:page>")
def frontend_pages(page):
    return send_from_directory(FRONTEND_DIR, page)


# ---------------- REGISTER ----------------

@app.route("/register", methods=["POST"])
def register():

    data = request.get_json()

    name = data.get("name")
    email = data.get("email")
    password = data.get("password")

    if not name or not email or not password:
        return jsonify({"message": "All fields are required"}), 400

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT id FROM users WHERE email = %s",
            (email,)
        )

        if cursor.fetchone():
            return jsonify({"message": "Email already registered"}), 409

        hashed_password = generate_password_hash(password)

        cursor.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)",
            (name, email, hashed_password)
        )

        connection.commit()

        return jsonify({"message": "Registration successful"}), 201

    except Exception as e:
        connection.rollback()
        return jsonify({"message": str(e)}), 500

    finally:
        cursor.close()
        connection.close()


# ---------------- LOGIN ----------------

@app.route("/login", methods=["POST"])
def login():

    data = request.get_json()

    email = data.get("email")
    password = data.get("password")

    if not email or not password:
        return jsonify({"message": "Email and password required"}), 400

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT * FROM users WHERE email = %s",
            (email,)
        )

        user = cursor.fetchone()

        if user and check_password_hash(user["password_hash"], password):

            session["user_id"] = user["id"]
            session["user_name"] = user["name"]

            return jsonify({
                "message": "Login successful",
                "name": user["name"]
            }), 200

        return jsonify({"message": "Invalid email or password"}), 401

    finally:
        cursor.close()
        connection.close()


# ---------------- CHECK SESSION ----------------

@app.route("/check-session", methods=["GET"])
def check_session():

    if "user_id" not in session:
        return jsonify({"loggedIn": False}), 401

    return jsonify({
        "loggedIn": True,
        "user_id": session["user_id"],
        "name": session.get("user_name")
    }), 200


# ---------------- LOGOUT ----------------

@app.route("/logout", methods=["POST"])
def logout():

    session.clear()

    return jsonify({"message": "Logged out successfully"}), 200


# ---------------- UPDATE EXPIRED TASKS ----------------

def update_expired_tasks(cursor, user_id):

    cursor.execute(
        """
        UPDATE tasks
        SET status = 'Expired'
        WHERE user_id = %s
        AND due_date < CURDATE()
        AND status = 'Pending'
        """,
        (user_id,)
    )


# ---------------- GET AND CREATE TASKS ----------------

@app.route("/tasks", methods=["GET", "POST"])
def tasks():

    if "user_id" not in session:
        return jsonify({"message": "Please login"}), 401

    user_id = session["user_id"]

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:

        update_expired_tasks(cursor, user_id)
        connection.commit()

        if request.method == "GET":

            cursor.execute(
                """
                SELECT id, user_id, title, description,
                       due_date, priority, status, created_at
                FROM tasks
                WHERE user_id = %s
                ORDER BY created_at DESC
                """,
                (user_id,)
            )

            task_list = cursor.fetchall()

            for task in task_list:
                if task["due_date"]:
                    task["due_date"] = task["due_date"].strftime("%Y-%m-%d")

                if task["created_at"]:
                    task["created_at"] = task["created_at"].strftime("%Y-%m-%d %H:%M:%S")

            return jsonify(task_list), 200

        if request.method == "POST":

            data = request.get_json()

            title = data.get("title")
            description = data.get("description", "")
            due_date = data.get("due_date")
            priority = data.get("priority", "Medium")

            if not title or not due_date:
                return jsonify({"message": "Title and due date required"}), 400

            if priority not in ["Low", "Medium", "High"]:
                return jsonify({"message": "Invalid priority"}), 400

            if date.fromisoformat(due_date) < date.today():
                return jsonify({"message": "Cannot create a task with a past due date"}), 400

            cursor.execute(
                """
                INSERT INTO tasks
                (user_id, title, description, due_date, priority, status)
                VALUES (%s, %s, %s, %s, %s, 'Pending')
                """,
                (user_id, title, description, due_date, priority)
            )

            connection.commit()

            return jsonify({"message": "Task created successfully"}), 201

    except ValueError:
        return jsonify({"message": "Invalid date format"}), 400

    except Exception as e:
        connection.rollback()
        return jsonify({"message": str(e)}), 500

    finally:
        cursor.close()
        connection.close()


# ---------------- UPDATE TASK ----------------

@app.route("/tasks/<int:task_id>", methods=["PUT"])
def update_task(task_id):

    if "user_id" not in session:
        return jsonify({"message": "Please login"}), 401

    user_id = session["user_id"]
    data = request.get_json()

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:

        update_expired_tasks(cursor, user_id)
        connection.commit()

        cursor.execute(
            "SELECT * FROM tasks WHERE id = %s AND user_id = %s",
            (task_id, user_id)
        )

        task = cursor.fetchone()

        if not task:
            return jsonify({"message": "Task not found"}), 404

        if task["status"] == "Expired":
            return jsonify({"message": "Expired tasks cannot be edited"}), 400

        if task["status"] == "Completed":
            return jsonify({"message": "Completed tasks cannot be edited"}), 400

        title = data.get("title", task["title"])
        description = data.get("description", task["description"])
        due_date = data.get("due_date", task["due_date"])
        priority = data.get("priority", task["priority"])

        if not title or not due_date:
            return jsonify({"message": "Title and due date required"}), 400

        if priority not in ["Low", "Medium", "High"]:
            return jsonify({"message": "Invalid priority"}), 400

        if isinstance(due_date, date):
            due_date = due_date.strftime("%Y-%m-%d")

        if date.fromisoformat(due_date) < date.today():
            return jsonify({"message": "Due date cannot be in the past"}), 400

        cursor.execute(
            """
            UPDATE tasks
            SET title = %s,
                description = %s,
                due_date = %s,
                priority = %s
            WHERE id = %s AND user_id = %s
            """,
            (title, description, due_date, priority, task_id, user_id)
        )

        connection.commit()

        return jsonify({"message": "Task updated successfully"}), 200

    except ValueError:
        return jsonify({"message": "Invalid date format"}), 400

    except Exception as e:
        connection.rollback()
        return jsonify({"message": str(e)}), 500

    finally:
        cursor.close()
        connection.close()


# ---------------- COMPLETE / UNDO TASK ----------------

@app.route("/tasks/<int:task_id>/complete", methods=["PUT"])
def complete_task():

    if "user_id" not in session:
        return jsonify({"message": "Please login"}), 401

    user_id = session["user_id"]

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:

        update_expired_tasks(cursor, user_id)
        connection.commit()

        cursor.execute(
            "SELECT * FROM tasks WHERE id = %s AND user_id = %s",
            (task_id, user_id)
        )

        task = cursor.fetchone()

        if not task:
            return jsonify({"message": "Task not found"}), 404

        if task["status"] == "Expired":
            return jsonify({"message": "Expired tasks cannot be completed"}), 400

        new_status = "Pending" if task["status"] == "Completed" else "Completed"

        cursor.execute(
            """
            UPDATE tasks
            SET status = %s
            WHERE id = %s AND user_id = %s
            """,
            (new_status, task_id, user_id)
        )

        connection.commit()

        return jsonify({
            "message": "Task status updated",
            "status": new_status
        }), 200

    except Exception as e:
        connection.rollback()
        return jsonify({"message": str(e)}), 500

    finally:
        cursor.close()
        connection.close()


# ---------------- DELETE TASK ----------------

@app.route("/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):

    if "user_id" not in session:
        return jsonify({"message": "Please login"}), 401

    user_id = session["user_id"]

    connection = get_db_connection()
    cursor = connection.cursor()

    try:

        cursor.execute(
            "DELETE FROM tasks WHERE id = %s AND user_id = %s",
            (task_id, user_id)
        )

        connection.commit()

        if cursor.rowcount == 0:
            return jsonify({"message": "Task not found"}), 404

        return jsonify({"message": "Task deleted successfully"}), 200

    except Exception as e:
        connection.rollback()
        return jsonify({"message": str(e)}), 500

    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=True
    )
