-- Complete Database Schema for Credit Card Payment System

CREATE DATABASE IF NOT EXISTS payment_system;
USE payment_system;

-- Users table
CREATE TABLE IF NOT EXISTS auth_user (
    id INT PRIMARY KEY AUTO_INCREMENT,
    password VARCHAR(128) NOT NULL,
    last_login DATETIME,
    is_superuser BOOLEAN DEFAULT FALSE,
    email VARCHAR(254) UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    role VARCHAR(10) DEFAULT 'USER',
    is_active BOOLEAN DEFAULT TRUE,
    is_staff BOOLEAN DEFAULT FALSE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- Cards table (stores only masked data, no CVV or full number)
CREATE TABLE IF NOT EXISTS cards_card (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    masked_card VARCHAR(19) NOT NULL,
    last4 VARCHAR(4) NOT NULL,
    expiry_date VARCHAR(7) NOT NULL,
    card_holder VARCHAR(255) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES auth_user(id) ON DELETE CASCADE,
    INDEX idx_user_cards (user_id)
);

-- Transactions table
CREATE TABLE IF NOT EXISTS transactions_transaction (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    card_id INT,
    amount DECIMAL(10,2) NOT NULL,
    status VARCHAR(10) DEFAULT 'PENDING',
    transaction_id VARCHAR(100) UNIQUE NOT NULL,
    response_data JSON,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES auth_user(id) ON DELETE CASCADE,
    FOREIGN KEY (card_id) REFERENCES cards_card(id) ON DELETE SET NULL,
    INDEX idx_user_transactions (user_id),
    INDEX idx_transaction_status (status),
    INDEX idx_created_at (created_at)
);

-- Insert sample data (password hashes are placeholders - actual hashes created by Django)
INSERT INTO auth_user (id, password, email, name, role, is_superuser, is_staff, is_active) VALUES
(1, 'pbkdf2_sha256$600000$abc123def456$hash', 'admin@example.com', 'Admin User', 'ADMIN', 1, 1, 1),
(2, 'pbkdf2_sha256$600000$def789ghi012$hash', 'user@example.com', 'Regular User', 'USER', 0, 0, 1);

-- Insert sample card (masked)
INSERT INTO cards_card (user_id, masked_card, last4, expiry_date, card_holder) VALUES
(2, '**** **** **** 1234', '1234', '12/2026', 'JOHN DOE');

-- Insert sample transactions
INSERT INTO transactions_transaction (user_id, card_id, amount, status, transaction_id, response_data) VALUES
(2, 1, 99.99, 'SUCCESS', 'TRANS-001-' || UUID(), '{"status": "SUCCESS", "message": "Payment processed"}'),
(2, 1, 150.50, 'FAILED', 'TRANS-002-' || UUID(), '{"status": "FAILED", "message": "Insufficient funds"}');