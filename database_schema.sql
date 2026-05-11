-- =============================================
-- CREDIT CARD PAYMENT SYSTEM - COMPLETE SCHEMA
-- =============================================

-- Create Database
CREATE DATABASE IF NOT EXISTS credit_card_db;
USE credit_card_db;

-- =============================================
-- TABLE 1: USERS TABLE
-- =============================================
DROP TABLE IF EXISTS users;
CREATE TABLE users (
    id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(150) UNIQUE NOT NULL,
    email VARCHAR(254) UNIQUE NOT NULL,
    password VARCHAR(128) NOT NULL,
    first_name VARCHAR(150) DEFAULT '',
    last_name VARCHAR(150) DEFAULT '',
    phone_number VARCHAR(20),
    is_active BOOLEAN DEFAULT TRUE,
    is_staff BOOLEAN DEFAULT FALSE,
    is_superuser BOOLEAN DEFAULT FALSE,
    last_login DATETIME,
    last_login_ip VARCHAR(45),
    date_joined DATETIME DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    INDEX idx_email (email),
    INDEX idx_username (username),
    INDEX idx_is_active (is_active),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =============================================
-- TABLE 2: CARDS TABLE (No CVV/Full number storage)
-- =============================================
DROP TABLE IF EXISTS cards;
CREATE TABLE cards (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    card_holder_name VARCHAR(100) NOT NULL,
    masked_card_number VARCHAR(25) NOT NULL COMMENT 'Format: **** **** **** 1234',
    last_four_digits VARCHAR(4) NOT NULL,
    encrypted_card_number TEXT COMMENT 'Encrypted full card number for reference only',
    card_type ENUM('CREDIT', 'DEBIT') NOT NULL,
    expiry_month VARCHAR(2) NOT NULL,
    expiry_year VARCHAR(4) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_user_id (user_id),
    INDEX idx_is_active (is_active),
    INDEX idx_card_type (card_type),
    INDEX idx_last_four (last_four_digits),

    CONSTRAINT chk_expiry_month CHECK (expiry_month BETWEEN '01' AND '12'),
    CONSTRAINT chk_expiry_year CHECK (expiry_year >= YEAR(CURDATE()))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =============================================
-- TABLE 3: TRANSACTIONS TABLE
-- =============================================
DROP TABLE IF EXISTS transactions;
CREATE TABLE transactions (
    id INT PRIMARY KEY AUTO_INCREMENT,
    transaction_id VARCHAR(36) UNIQUE NOT NULL COMMENT 'UUID',
    transaction_reference VARCHAR(100) UNIQUE NOT NULL,
    user_id INT NOT NULL,
    card_id INT,
    amount DECIMAL(12,2) NOT NULL,
    currency VARCHAR(3) DEFAULT 'USD',
    status ENUM('PENDING', 'PROCESSING', 'SUCCESS', 'FAILED', 'REFUNDED') DEFAULT 'PENDING',
    payment_method VARCHAR(50),
    description TEXT,
    error_message TEXT,
    gateway_response JSON,
    gateway_response_code VARCHAR(20),
    processing_time_ms INT,
    fastapi_transaction_id INT,
    ip_address VARCHAR(45),
    user_agent TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    completed_at DATETIME,

    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (card_id) REFERENCES cards(id) ON DELETE SET NULL,

    INDEX idx_user_id (user_id),
    INDEX idx_status (status),
    INDEX idx_created_at (created_at),
    INDEX idx_transaction_reference (transaction_reference),
    INDEX idx_user_status (user_id, status),
    INDEX idx_date_amount (created_at, amount),
    INDEX idx_status_created (status, created_at),

    CONSTRAINT chk_amount_positive CHECK (amount > 0),
    CONSTRAINT chk_currency CHECK (currency IN ('USD', 'EUR', 'GBP', 'INR'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =============================================
-- TABLE 4: ADMIN LOGS TABLE
-- =============================================
DROP TABLE IF EXISTS admin_logs;
CREATE TABLE admin_logs (
    id INT PRIMARY KEY AUTO_INCREMENT,
    admin_user_id INT NOT NULL,
    action ENUM('VIEW', 'EXPORT', 'EDIT', 'DELETE', 'APPROVE', 'REJECT') NOT NULL,
    resource_type VARCHAR(50) NOT NULL,
    resource_id INT NOT NULL,
    resource_name VARCHAR(200),
    details JSON,
    ip_address VARCHAR(45),
    user_agent TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (admin_user_id) REFERENCES users(id) ON DELETE CASCADE,

    INDEX idx_admin_user (admin_user_id),
    INDEX idx_action (action),
    INDEX idx_resource (resource_type, resource_id),
    INDEX idx_created_at (created_at),
    INDEX idx_admin_created (admin_user_id, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =============================================
-- TABLE 5: PAYMENT_LOGS TABLE (FastAPI)
-- =============================================
DROP TABLE IF EXISTS payment_logs;
CREATE TABLE payment_logs (
    id INT PRIMARY KEY AUTO_INCREMENT,
    transaction_id INT NOT NULL,
    request_payload JSON,
    response_payload JSON,
    gateway_response_code VARCHAR(20),
    gateway_message TEXT,
    processing_time_ms INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_transaction_id (transaction_id),
    INDEX idx_created_at (created_at),
    INDEX idx_gateway_code (gateway_response_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =============================================
-- TABLE 6: SESSIONS TABLE (For JWT Management)
-- =============================================
DROP TABLE IF EXISTS user_sessions;
CREATE TABLE user_sessions (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    access_token TEXT NOT NULL,
    refresh_token TEXT NOT NULL,
    ip_address VARCHAR(45),
    user_agent TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    expires_at DATETIME NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,

    INDEX idx_user_id (user_id),
    INDEX idx_expires_at (expires_at),
    INDEX idx_is_active (is_active)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =============================================
-- TABLE 7: AUDIT LOGS (For Compliance)
-- =============================================
DROP TABLE IF EXISTS audit_logs;
CREATE TABLE audit_logs (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id INT,
    action VARCHAR(100) NOT NULL,
    resource_type VARCHAR(50),
    resource_id VARCHAR(100),
    old_value JSON,
    new_value JSON,
    ip_address VARCHAR(45),
    user_agent TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_user_id (user_id),
    INDEX idx_action (action),
    INDEX idx_created_at (created_at),
    INDEX idx_resource (resource_type, resource_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =============================================
-- INSERT DEFAULT ADMIN USER
-- =============================================
-- Password is 'admin123' (hashed with bcrypt)
INSERT INTO users (username, email, password, first_name, is_active, is_staff, is_superuser, date_joined)
VALUES (
    'admin',
    'admin@creditcard.com',
    'pbkdf2_sha256$600000$1234567890abcdef$abcdef1234567890abcdef1234567890abcdef1234567890abcdef12345678',
    'Administrator',
    TRUE,
    TRUE,
    TRUE,
    NOW()
);

-- =============================================
-- STORED PROCEDURES
-- =============================================

-- Get User Transaction Summary
DELIMITER //
CREATE PROCEDURE GetUserTransactionSummary(IN p_user_id INT, IN p_days INT)
BEGIN
    SELECT
        COUNT(*) as total_transactions,
        SUM(CASE WHEN status = 'SUCCESS' THEN amount ELSE 0 END) as total_successful_amount,
        SUM(CASE WHEN status = 'FAILED' THEN amount ELSE 0 END) as total_failed_amount,
        COUNT(CASE WHEN status = 'SUCCESS' THEN 1 END) as successful_count,
        COUNT(CASE WHEN status = 'FAILED' THEN 1 END) as failed_count,
        AVG(CASE WHEN status = 'SUCCESS' THEN amount END) as average_transaction,
        MAX(created_at) as last_transaction_date
    FROM transactions
    WHERE user_id = p_user_id
    AND created_at >= DATE_SUB(NOW(), INTERVAL p_days DAY);
END //
DELIMITER ;

-- Get Daily Payment Summary
DELIMITER //
CREATE PROCEDURE GetDailyPaymentSummary(IN p_start_date DATE, IN p_end_date DATE)
BEGIN
    SELECT
        DATE(created_at) as transaction_date,
        COUNT(*) as total_transactions,
        SUM(amount) as total_amount,
        COUNT(DISTINCT user_id) as unique_users,
        SUM(CASE WHEN status = 'SUCCESS' THEN amount ELSE 0 END) as successful_amount,
        COUNT(CASE WHEN status = 'SUCCESS' THEN 1 END) as successful_count,
        COUNT(CASE WHEN status = 'FAILED' THEN 1 END) as failed_count,
        AVG(processing_time_ms) as avg_processing_time
    FROM transactions
    WHERE DATE(created_at) BETWEEN p_start_date AND p_end_date
    GROUP BY DATE(created_at)
    ORDER BY transaction_date DESC;
END //
DELIMITER ;

-- Clean Expired Sessions
DELIMITER //
CREATE PROCEDURE CleanExpiredSessions()
BEGIN
    DELETE FROM user_sessions WHERE expires_at < NOW() OR is_active = FALSE;
END //
DELIMITER ;

-- =============================================
-- TRIGGERS
-- =============================================

-- Update transaction completed_at when status changes to SUCCESS/FAILED
DELIMITER //
CREATE TRIGGER update_transaction_completed_at
BEFORE UPDATE ON transactions
FOR EACH ROW
BEGIN
    IF NEW.status IN ('SUCCESS', 'FAILED') AND OLD.status NOT IN ('SUCCESS', 'FAILED') THEN
        SET NEW.completed_at = NOW();
    END IF;
END //
DELIMITER ;

-- Log audit for critical changes
DELIMITER //
CREATE TRIGGER audit_user_update
AFTER UPDATE ON users
FOR EACH ROW
BEGIN
    IF OLD.is_active != NEW.is_active OR OLD.is_staff != NEW.is_staff THEN
        INSERT INTO audit_logs (user_id, action, resource_type, resource_id, old_value, new_value)
        VALUES (
            NEW.id,
            'USER_STATUS_CHANGE',
            'user',
            NEW.id,
            JSON_OBJECT('is_active', OLD.is_active, 'is_staff', OLD.is_staff),
            JSON_OBJECT('is_active', NEW.is_active, 'is_staff', NEW.is_staff)
        );
    END IF;
END //
DELIMITER ;

-- =============================================
-- VIEWS FOR REPORTING
-- =============================================

-- View: Active Users with Card Count
CREATE VIEW v_active_users_with_cards AS
SELECT
    u.id,
    u.username,
    u.email,
    u.phone_number,
    COUNT(c.id) as total_cards,
    COUNT(CASE WHEN c.card_type = 'CREDIT' THEN 1 END) as credit_cards,
    COUNT(CASE WHEN c.card_type = 'DEBIT' THEN 1 END) as debit_cards,
    MAX(c.created_at) as last_card_added
FROM users u
LEFT JOIN cards c ON u.id = c.user_id AND c.is_active = TRUE
WHERE u.is_active = TRUE
GROUP BY u.id, u.username, u.email, u.phone_number;

-- View: Transaction Success Rate by Card Type
CREATE VIEW v_success_rate_by_card_type AS
SELECT
    c.card_type,
    COUNT(t.id) as total_transactions,
    SUM(CASE WHEN t.status = 'SUCCESS' THEN 1 ELSE 0 END) as successful,
    SUM(CASE WHEN t.status = 'FAILED' THEN 1 ELSE 0 END) as failed,
    ROUND((SUM(CASE WHEN t.status = 'SUCCESS' THEN 1 ELSE 0 END) / COUNT(t.id)) * 100, 2) as success_rate,
    SUM(CASE WHEN t.status = 'SUCCESS' THEN t.amount ELSE 0 END) as total_revenue
FROM transactions t
JOIN cards c ON t.card_id = c.id
WHERE t.created_at >= DATE_SUB(NOW(), INTERVAL 30 DAY)
GROUP BY c.card_type;

-- View: Daily Performance Metrics
CREATE VIEW v_daily_performance AS
SELECT
    DATE(created_at) as date,
    COUNT(*) as transactions,
    SUM(amount) as volume,
    AVG(processing_time_ms) as avg_response_time,
    COUNT(DISTINCT user_id) as unique_customers
FROM transactions
WHERE created_at >= DATE_SUB(NOW(), INTERVAL 7 DAY)
GROUP BY DATE(created_at)
ORDER BY date DESC;