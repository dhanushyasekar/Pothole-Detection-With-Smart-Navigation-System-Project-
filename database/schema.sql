CREATE DATABASE IF NOT EXISTS pothole_db;
USE pothole_db;

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(120) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    role ENUM('user', 'admin', 'super_admin') NOT NULL DEFAULT 'user',
    account_status ENUM('active', 'disabled') NOT NULL DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS pothole_reports (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    image_path VARCHAR(255) NOT NULL,
    latitude DECIMAL(10,7),
    longitude DECIMAL(10,7),
    location_text VARCHAR(255),
    severity ENUM('low', 'medium', 'high') NOT NULL,
    status ENUM('pending', 'verified', 'rejected', 'repaired') NOT NULL DEFAULT 'pending',
    reported_date DATE,
    reported_time TIME,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS activity_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    action VARCHAR(255) NOT NULL,
    action_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);



USE pothole_db;

INSERT INTO users (full_name, email, password, role)
VALUES (
    'Gangadharan',
    'hackerin322@gmail.com',
    'scrypt:32768:8:1$DAPFsS8G1vSpfisn$c988e0699be538
    5ee63e6d368f75fff9c1fb43ff2c51ca209e3c8d71158e16dc4f6b
    d12d9886bd1e1f8df6192e727501ce02ccc4cfa1b584a598e28633a50555',
    'super_admin'
);



update users set password = 'scrypt:32768:8:1$DuawPmOUTFZ9duim$4c7e6148b06fdc01faf3f315c3fc851016a0a191705788f383da911ffc542c284391eba447b47cc560250e1da562757ff345ab48fd81a3a7008caded03b6d652'

where email = 'hackerin322@gmail.com';