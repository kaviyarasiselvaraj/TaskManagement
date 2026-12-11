# Task Management Application

A full-stack Task Management Application that helps users create, manage, track, and organize their daily tasks.

## Features

- User Registration and Login
- User Authentication and Authorization
- Create, View, Update, and Delete Tasks
- Mark Tasks as Completed
- Automatic Expired Task Handling
- Search Tasks by Title and Description
- Search Tasks by Due Date
- Filter Tasks by Status and Priority
- Sort Tasks
- Dashboard Analytics
- Responsive Design for Mobile and Tablet
- User-wise Task Management

## Technologies Used

**Frontend**
- HTML
- CSS
- JavaScript

**Backend**
- Python
- Flask

**Database**
- MySQL

**Tools**
- Visual Studio Code
- MySQL Workbench
- Git and GitHub

## Project Structure

```text
TaskManagement/
│
├── backend/
│   ├── app.py
│   └── database.py
│
├── frontend/
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   ├── style.css
│   └── script.js
│
├── .gitignore
├── requirements.txt
└── README.md
```

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/kaviyarasiselvaraj/TaskManagement.git
```

### 2. Open the Project Folder

```bash
cd TaskManagement
```

### 3. Install Required Packages

```bash
pip install -r requirements.txt
```

### 4. Configure MySQL Database

Create a MySQL database named:

```sql
CREATE DATABASE task_management;
```

Create the required `users` and `tasks` tables using the project database schema.

### 5. Configure Environment Variables

Create a `.env` file in the main project folder.

Add your MySQL password:

```env
MYSQL_PASSWORD=your_mysql_password
```

Replace the value with your own MySQL password.

### 6. Run the Application

```bash
python backend/app.py
```

Open the application in your browser:

```text
http://127.0.0.1:5000
```

## Author

**Kaviyarasi S**

## GitHub Repository

https://github.com/kaviyarasiselvaraj/TaskManagement