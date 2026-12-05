# 🎓 Student Complaint Management System

A web-based platform designed to simplify and digitize the student complaint process in colleges. It provides a centralized system where students can submit complaints, track their status, and receive updates while faculty and administrators manage and resolve complaints efficiently.

## 📌 Project Overview

The Student Complaint Management System aims to replace traditional complaint methods with a transparent, efficient, and user-friendly digital platform.

Students can submit complaints related to academics, faculty, examinations, hostels, infrastructure, and other college facilities.

## 🎯 Objectives

- Digitize the college complaint management process.
- Provide a centralized complaint submission platform.
- Allow students to track complaint status.
- Improve communication between students and faculty.
- Help administrators monitor and manage complaints.
- Generate reports and analyze complaint statistics.

## ✨ Key Features

- **Secure Login:** Authentication for students, faculty, and administrators.
- **Complaint Submission:** Students can submit complaints through an online form.
- **Complaint Tracking:** Track complaint status using a unique complaint ID.
- **Priority Management:** Categorize complaints according to their priority.
- **Department Routing:** Forward complaints to the relevant department.
- **Student Dashboard:** View submitted complaints and their progress.
- **Faculty Dashboard:** Review and manage assigned complaints.
- **Admin Dashboard:** Monitor complaints across departments.
- **Search and Filter:** Search complaints using different parameters.
- **Analytics:** Visualize complaint statistics and reports.

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| HTML5 | Frontend Structure |
| CSS3 | Styling and Design |
| Python | Programming Language |
| Flask | Backend Framework |
| MySQL | Database Management |
| Power BI | Data Visualization |
| VS Code | Development Environment |
| Git & GitHub | Version Control |

## 📂 Project Structure

```text
Student-Complaint-Management-System/
│
├── app.py
├── templates/
│   └── HTML Files
│
├── static/
│   ├── css/
│   ├── js/
│   └── images/
│
├── database/
│   └── database.sql
│
├── requirements.txt
├── README.md
└── .gitignore
```

*Note: Folder structure may vary according to the actual project files.*

## ⚙️ Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/kaushikakshatravi-prog/Student-Complaint-Management-System.git
```

### 2. Open Project Folder

```bash
cd Student-Complaint-Management-System
```

### 3. Create Virtual Environment

```bash
python -m venv venv
```

### 4. Activate Virtual Environment

For Windows:

```bash
venv\Scripts\activate
```

### 5. Install Dependencies

```bash
pip install -r requirements.txt
```

### 6. Configure MySQL Database

- Start your MySQL server.
- Create the required database.
- Import the provided SQL file, if available.
- Configure your database connection using environment variables.

### 7. Run the Application

```bash
python app.py
```

Open your browser and visit:

```text
http://127.0.0.1:5000/
```

## 🔐 Security

- Keep database credentials private.
- Store secret keys in environment variables.
- Never upload `.env` files or passwords to GitHub.
- Use proper authentication and authorization.

## 🚀 Future Enhancements

- AI-based complaint categorization.
- Email notifications for complaint updates.
- Automatic complaint escalation.
- Anonymous complaint submission.
- Advanced analytics and reporting.
- Student feedback and satisfaction system.

## 👨‍💻 Project Team

**Developed as a College Mini Project**

- Akshat Ravi Kaushik
- Janvi Bhatnagar
- Aaram Maurya

## 🎓 Project Purpose

This project is developed as an academic initiative to improve the complaint management process and create a transparent communication system between students, faculty, and college administration.

---

⭐ If you find this project useful, consider giving this repository a star!
