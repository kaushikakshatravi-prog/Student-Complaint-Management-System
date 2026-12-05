DROP DATABASE IF EXISTS scms;
CREATE DATABASE scms CHARACTER SET utf8mb4;
USE scms;

CREATE TABLE departments (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(80) NOT NULL UNIQUE
);

CREATE TABLE categories (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(80) NOT NULL,
  department_id INT NOT NULL,
  `sensitive` TINYINT NOT NULL DEFAULT 0,
  FOREIGN KEY (department_id) REFERENCES departments(id)
);

CREATE TABLE users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(80) NOT NULL,
  email VARCHAR(120) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  role ENUM('student','head','admin') NOT NULL DEFAULT 'student',
  department_id INT NULL,
  FOREIGN KEY (department_id) REFERENCES departments(id)
);

CREATE TABLE complaints (
  id INT AUTO_INCREMENT PRIMARY KEY,
  complaint_code VARCHAR(20) NOT NULL UNIQUE,
  user_id INT NOT NULL,
  category_id INT NOT NULL,
  department_id INT NOT NULL,
  priority ENUM('Low','Medium','High','Urgent') NOT NULL,
  title VARCHAR(150) NOT NULL,
  description TEXT NOT NULL,
  status ENUM('Submitted','In Review','In Progress','Resolved','Escalated') NOT NULL DEFAULT 'Submitted',
  is_anonymous TINYINT NOT NULL DEFAULT 0,
  is_community TINYINT NOT NULL DEFAULT 0,
  attachment VARCHAR(255) NULL,
  escalation_level INT NOT NULL DEFAULT 0,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(id),
  FOREIGN KEY (category_id) REFERENCES categories(id),
  FOREIGN KEY (department_id) REFERENCES departments(id)
);

CREATE TABLE updates (
  id INT AUTO_INCREMENT PRIMARY KEY,
  complaint_id INT NOT NULL,
  status VARCHAR(30) NOT NULL,
  message TEXT,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (complaint_id) REFERENCES complaints(id)
);

CREATE TABLE votes (
  complaint_id INT NOT NULL,
  user_id INT NOT NULL,
  PRIMARY KEY (complaint_id, user_id)
);

CREATE TABLE feedback (
  complaint_id INT PRIMARY KEY,
  rating INT NOT NULL,
  comment TEXT,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE notifications (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  message VARCHAR(255) NOT NULL,
  is_read TINYINT NOT NULL DEFAULT 0,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO departments (name) VALUES ('Academics'),('Hostel'),('IT Services'),('Administration'),('Library');

INSERT INTO categories (name, department_id, `sensitive`) VALUES
('Exam/Grades',1,0),('Faculty Issue',1,0),('Hostel Maintenance',2,0),('Ragging',4,1),
('Harassment',4,1),('Wi-Fi/Network',3,0),('Fees/Admin',4,0),('Library Resources',5,0);

CREATE VIEW v_complaints AS
SELECT c.complaint_code, c.priority, c.status, c.is_community, c.is_anonymous, c.escalation_level,
       c.created_at, c.updated_at,
       CASE WHEN c.status = 'Resolved' THEN TIMESTAMPDIFF(HOUR, c.created_at, c.updated_at) END AS hours_to_resolve,
       d.name AS department, cat.name AS category, f.rating
FROM complaints c
JOIN departments d ON d.id = c.department_id
JOIN categories cat ON cat.id = c.category_id
LEFT JOIN feedback f ON f.complaint_id = c.id;

CREATE VIEW v_dept_workload AS
SELECT d.name AS department, COUNT(*) AS total,
       SUM(c.status <> 'Resolved') AS pending,
       SUM(c.status = 'Escalated') AS escalated
FROM complaints c JOIN departments d ON d.id = c.department_id
GROUP BY d.name;
