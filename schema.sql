CREATE DATABASE IF NOT EXISTS notes_system;
USE notes_system;

CREATE TABLE users(
 id INT AUTO_INCREMENT PRIMARY KEY,
 name VARCHAR(100),
 email VARCHAR(100) UNIQUE,
 phone VARCHAR(20),
 age VARCHAR(10),
 password VARCHAR(255),
 profile_image VARCHAR(255),
 otp VARCHAR(10)
);

CREATE TABLE notes(
 id INT AUTO_INCREMENT PRIMARY KEY,
 user_id INT,
 title VARCHAR(255),
 content TEXT,
 image VARCHAR(255),
 category VARCHAR(100),
 priority ENUM('Low','Normal','High') DEFAULT 'Normal',
 pinned BOOLEAN DEFAULT 0,
 deleted BOOLEAN DEFAULT 0,
 FOREIGN KEY(user_id) REFERENCES users(id)
);
