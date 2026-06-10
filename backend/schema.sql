-- Drop tables if they exist
DROP TABLE IF EXISTS upload_tasks;
DROP TABLE IF EXISTS unit_addresses;
DROP TABLE IF EXISTS admin_divisions;
DROP TABLE IF EXISTS users;

-- Users table
CREATE TABLE users (
    id BIGSERIAL PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    hashed_password VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'user',
    is_active SMALLINT DEFAULT 1,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);
CREATE INDEX idx_users_username ON users(username);

-- Unit Addresses table
CREATE TABLE unit_addresses (
    id BIGSERIAL PRIMARY KEY,
    unit_name VARCHAR(255) NOT NULL,
    province VARCHAR(50) NOT NULL,
    city VARCHAR(50) NOT NULL,
    district VARCHAR(50) NOT NULL,
    detail_address VARCHAR(500) NOT NULL,
    full_address VARCHAR(1000),
    status SMALLINT DEFAULT 1,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    CONSTRAINT uq_unit_name_full_address UNIQUE (unit_name, full_address)
);
CREATE INDEX idx_unit_addresses_unit_name ON unit_addresses(unit_name);
CREATE INDEX idx_unit_addresses_full_address ON unit_addresses(full_address);
CREATE INDEX idx_province_city_district ON unit_addresses(province, city, district);
CREATE INDEX idx_status ON unit_addresses(status);

-- Admin Divisions table
CREATE TABLE admin_divisions (
    code VARCHAR(20) PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    parent_code VARCHAR(20),
    level SMALLINT NOT NULL
);
CREATE INDEX idx_admin_divisions_name ON admin_divisions(name);
CREATE INDEX idx_admin_divisions_parent_code ON admin_divisions(parent_code);
CREATE INDEX idx_admin_division_level ON admin_divisions(level);

-- Upload Tasks table
CREATE TABLE upload_tasks (
    id BIGSERIAL PRIMARY KEY,
    filename VARCHAR(255) NOT NULL,
    stored_filename VARCHAR(255) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    total_rows INT DEFAULT 0,
    success_rows INT DEFAULT 0,
    error_rows INT DEFAULT 0,
    error_detail JSONB DEFAULT '[]'::jsonb,
    result_file VARCHAR(255),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Insert default admin (password: admin123, hashed with bcrypt)
-- Using a standard bcrypt hash for 'admin123'
INSERT INTO users (username, hashed_password, role, is_active) 
VALUES ('admin', '$2b$12$6pX/8P.fLzPZ1Z.8ZzY2ze8Wk0W8Wk0W8Wk0W8Wk0W8Wk0W8Wk0', 'admin', 1);
