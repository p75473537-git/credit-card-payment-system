CREATE DATABASE IF NOT EXISTS credit_card_db;
USE credit_card_db;

-- Users table (extends Django's auth_user)
CREATE TABLE IF NOT EXISTS users (
    id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(150) UNIQUE NOT NULL,
    password VARCHAR(128) NOT NULL,
    email VARCHAR(254) NOT NULL,
    first_name VARCHAR(150),
    last_name VARCHAR(150),
    phone VARCHAR(15),
    address TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    is_staff BOOLEAN DEFAULT FALSE,
    is_superuser BOOLEAN DEFAULT FALSE,
    last_login DATETIME,
    date_joined DATETIME DEFAULT CURRENT_TIMESTAMP,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- Cards table
CREATE TABLE IF NOT EXISTS cards (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    card_type VARCHAR(10) NOT NULL,
    card_holder_name VARCHAR(100) NOT NULL,
    masked_number VARCHAR(20) NOT NULL,
    last_four VARCHAR(4) NOT NULL,
    encrypted_card_number TEXT NOT NULL,
    expiry_month VARCHAR(2) NOT NULL,
    expiry_year VARCHAR(4) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_user_cards (user_id),
    INDEX idx_active (is_active)
);

-- Transactions table
CREATE TABLE IF NOT EXISTS transactions (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    card_id INT NOT NULL,
    amount DECIMAL(10,2) NOT NULL,
    currency VARCHAR(3) DEFAULT 'USD',
    status ENUM('PENDING', 'SUCCESS', 'FAILED') DEFAULT 'PENDING',
    description TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (card_id) REFERENCES cards(id),
    INDEX idx_user_transactions (user_id),
    INDEX idx_status (status),
    INDEX idx_date (created_at)
);

-- Admin logs table
CREATE TABLE IF NOT EXISTS admin_logs (
    id INT PRIMARY KEY AUTO_INCREMENT,
    action VARCHAR(50) NOT NULL,
    admin_id INT,
    details TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_admin_logs (admin_id),
    INDEX idx_action (action),
    INDEX idx_date (created_at)
);

-- Insert default admin user (password: admin123)
INSERT INTO users (username, password, email, first_name, last_name, is_staff, is_superuser, is_active, date_joined)
VALUES ('admin', 'pbkdf2_sha256$600000$1234567890$abcdefghijklmnopqrstuvwxyz1234567890', 'admin@example.com', 'Admin', 'User', TRUE, TRUE, TRUE, NOW());

-- Insert sample transaction for testing
INSERT INTO admin_logs (action, admin_id, details, created_at)
VALUES ('SYSTEM_START', 1, 'System initialized', NOW());

-- Create indexes for better performance
CREATE INDEX idx_transactions_user_status ON transactions(user_id, status);
CREATE INDEX idx_transactions_date_amount ON transactions(created_at, amount);