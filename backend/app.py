
from flask import Flask, request, jsonify, send_from_directory, session
from werkzeug.security import generate_password_hash, check_password_hash
from database import get_db_connection
import os

app = Flask(__name__)

app.secret_key = "taskflow_development_secret_key_change_later"

FRONTEND_FOLDER = os.path.abspath(
    os.path.join(os.path.dirname(__file__), '..', 'frontend')
)


# FRONTEND PAGES

@app.route('/')
def home():

    if 'user_id' in session:
        return send_from_directory(FRONTEND_FOLDER, 'index.html')

    return send_from_directory(FRONTEND_FOLDER, 'login.html')


@app.route('/<page>')
def frontend_pages(page):

    allowed_pages = [
        'login.html',
        'register.html',
        'style.css',
        'script.js'
    ]

    if page in allowed_pages:
        return send_from_directory(FRONTEND_FOLDER, page)

    return "Page not found", 404


# USER REGISTRATION

@app.route('/register', methods=['POST'])
def register():

    data = request.get_json()

    if not data:
        return jsonify({'message': 'Invalid request'}), 400

    name = data.get('name', '').strip()
    email = data.get('email', '').strip()
    password = data.get('password', '')

    if not name or not email or not password:
        return jsonify({'message': 'All fields are required'}), 400

    if len(password) < 8:
        return jsonify({
            'message': 'Password must contain at least 8 characters'
        }), 400

    hashed_password = generate_password_hash(password)

    connection = get_db_connection()
    cursor = connection.cursor()

    try:

        cursor.execute(
            """
            INSERT INTO users (name, email, password_hash)
            VALUES (%s, %s, %s)
            """,
            (name, email, hashed_password)
        )

        connection.commit()

        return jsonify({
            'message': 'Registration successful! You can now login.'
        }), 201

    except Exception as error:

        connection.rollback()
        print("Registration error:", error)

        return jsonify({
            'message': 'Email already exists or registration failed.'
        }), 400

    finally:
        cursor.close()
        connection.close()


# USER LOGIN

@app.route('/login', methods=['POST'])
def login():

    data = request.get_json()

    if not data:
        return jsonify({'message': 'Invalid request'}), 400

    email = data.get('email', '').strip()
    password = data.get('password', '')

    if not email or not password:
        return jsonify({
            'message': 'Enter email and password'
        }), 400

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:

        cursor.execute(
            "SELECT * FROM users WHERE email = %s",
            (email,)
        )

        user = cursor.fetchone()

        if user and check_password_hash(
            user['password_hash'], password
        ):

            session.clear()
            session['user_id'] = user['id']
            session['user_name'] = user['name']

            return jsonify({
                'message': 'Login successful!',
                'user': user['name']
            }), 200

        return jsonify({
            'message': 'Invalid email or password'
        }), 401

    finally:
        cursor.close()
        connection.close()


# USER LOGOUT

@app.route('/logout', methods=['POST'])
def logout():

    session.clear()

    return jsonify({
        'message': 'Logged out successfully'
    }), 200


# CHECK LOGIN SESSION

@app.route('/check-session')
def check_session():

    if 'user_id' in session:

        return jsonify({
            'logged_in': True,
            'user_id': session['user_id'],
            'user_name': session['user_name']
        }), 200

    return jsonify({
        'logged_in': False
    }), 401


# CREATE AND VIEW TASKS

@app.route('/tasks', methods=['GET', 'POST'])
def tasks():

    if 'user_id' not in session:
        return jsonify({
            'message': 'Please login first'
        }), 401

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:

        # CREATE TASK

        if request.method == 'POST':

            data = request.get_json()

            if not data:
                return jsonify({
                    'message': 'Invalid request'
                }), 400

            title = data.get('title', '').strip()
            description = data.get('description', '')
            due_date = data.get('due_date') or None
            priority = data.get('priority', 'Medium')

            if not title:
                return jsonify({
                    'message': 'Task title is required'
                }), 400

            if priority not in ['High', 'Medium', 'Low']:
                return jsonify({
                    'message': 'Invalid priority'
                }), 400

            cursor.execute(
                """
                INSERT INTO tasks
                (user_id, title, description, due_date, priority)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    session['user_id'],
                    title,
                    description,
                    due_date,
                    priority
                )
            )

            connection.commit()

            return jsonify({
                'message': 'Task created successfully!'
            }), 201

        # AUTOMATICALLY UPDATE EXPIRED TASKS

        cursor.execute(
            """
            UPDATE tasks
            SET status = 'Expired'
            WHERE user_id = %s
            AND status = 'Pending'
            AND due_date < CURDATE()
            """,
            (session['user_id'],)
        )

        connection.commit()

        # GET ALL TASKS

        cursor.execute(
            """
            SELECT id, title, description, due_date, priority, status
            FROM tasks
            WHERE user_id = %s
            ORDER BY id DESC
            """,
            (session['user_id'],)
        )

        all_tasks = cursor.fetchall()

        for task in all_tasks:

            if task['due_date']:
                task['due_date'] = task['due_date'].isoformat()

        return jsonify(all_tasks), 200

    finally:
        cursor.close()
        connection.close()


# UPDATE TASK

@app.route('/tasks/<int:task_id>', methods=['PUT'])
def update_task(task_id):

    if 'user_id' not in session:
        return jsonify({
            'message': 'Please login first'
        }), 401

    data = request.get_json()

    if not data:
        return jsonify({
            'message': 'Invalid request'
        }), 400

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:

        # CHECK TASK OWNER AND CURRENT STATUS

        cursor.execute(
            """
            SELECT id, status, due_date
            FROM tasks
            WHERE id = %s AND user_id = %s
            """,
            (task_id, session['user_id'])
        )

        existing_task = cursor.fetchone()

        if not existing_task:
            return jsonify({
                'message': 'Task not found'
            }), 404

        # EXPIRED TASK CANNOT BE UPDATED

        if existing_task['status'] == 'Expired':
            return jsonify({
                'message': 'Expired tasks cannot be edited or completed.'
            }), 400

        # CHECK IF TASK HAS EXPIRED

        cursor.execute(
            """
            UPDATE tasks
            SET status = 'Expired'
            WHERE id = %s
            AND user_id = %s
            AND status = 'Pending'
            AND due_date < CURDATE()
            """,
            (task_id, session['user_id'])
        )

        if cursor.rowcount > 0:
            connection.commit()

            return jsonify({
                'message': 'Task has expired and cannot be updated.'
            }), 400

        title = data.get('title', '').strip()
        description = data.get('description', '')
        due_date = data.get('due_date') or None
        priority = data.get('priority', 'Medium')
        status = data.get('status', 'Pending')

        if not title:
            return jsonify({
                'message': 'Task title is required'
            }), 400

        if priority not in ['High', 'Medium', 'Low']:
            return jsonify({
                'message': 'Invalid priority'
            }), 400

        if status not in ['Pending', 'Completed']:
            return jsonify({
                'message': 'Invalid status'
            }), 400

        # COMPLETED TASKS MUST REMAIN COMPLETED

        if existing_task['status'] == 'Completed':
            status = 'Completed'

        # UPDATE TASK DETAILS

        cursor.execute(
            """
            UPDATE tasks
            SET title = %s,
                description = %s,
                due_date = %s,
                priority = %s,
                status = %s
            WHERE id = %s AND user_id = %s
            """,
            (
                title,
                description,
                due_date,
                priority,
                status,
                task_id,
                session['user_id']
            )
        )

        connection.commit()

        # CHECK NEW DUE DATE

        cursor.execute(
            """
            UPDATE tasks
            SET status = 'Expired'
            WHERE id = %s
            AND user_id = %s
            AND status = 'Pending'
            AND due_date < CURDATE()
            """,
            (task_id, session['user_id'])
        )

        connection.commit()

        return jsonify({
            'message': 'Task updated successfully!'
        }), 200

    finally:
        cursor.close()
        connection.close()


# DELETE TASK

@app.route('/tasks/<int:task_id>', methods=['DELETE'])
def delete_task(task_id):

    if 'user_id' not in session:
        return jsonify({
            'message': 'Please login first'
        }), 401

    connection = get_db_connection()
    cursor = connection.cursor()

    try:

        cursor.execute(
            """
            DELETE FROM tasks
            WHERE id = %s AND user_id = %s
            """,
            (task_id, session['user_id'])
        )

        if cursor.rowcount == 0:
            return jsonify({
                'message': 'Task not found'
            }), 404

        connection.commit()

        return jsonify({
            'message': 'Task deleted successfully!'
        }), 200

    finally:
        cursor.close()
        connection.close()


if __name__ == '__main__':
    app.run(debug=True)
