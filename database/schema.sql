
-- ==========================================
-- INVENTORY MANAGEMENT SYSTEM
-- Database: inventory_db
-- ==========================================

-- 1. USERS
CREATE TABLE IF NOT EXISTS users (
    user_id SERIAL PRIMARY KEY,
    username VARCHAR(100) UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    full_name VARCHAR(150) NOT NULL,
    role VARCHAR(20) NOT NULL
        CHECK (role IN ('admin', 'employee')),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. CUSTOMERS
CREATE TABLE IF NOT EXISTS customers (
    customer_id SERIAL PRIMARY KEY,
    full_name VARCHAR(150) NOT NULL,
    email VARCHAR(150) UNIQUE,
    phone VARCHAR(30),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 3. MAIN INVENTORY ITEMS
CREATE TABLE IF NOT EXISTS inventory_items (
    item_id SERIAL PRIMARY KEY,
    category VARCHAR(20) NOT NULL
        CHECK (category IN ('yarn', 'accessory', 'tool')),
    item_name VARCHAR(150) NOT NULL,
    quantity NUMERIC(12,2) NOT NULL DEFAULT 0
        CHECK (quantity >= 0),
    unit VARCHAR(30) NOT NULL,
    unit_cost NUMERIC(12,2) NOT NULL DEFAULT 0
        CHECK (unit_cost >= 0),
    image_path TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 4. YARN DETAILS
CREATE TABLE IF NOT EXISTS yarn_details (
    item_id INTEGER PRIMARY KEY
        REFERENCES inventory_items(item_id)
        ON DELETE CASCADE,

    yarn_type VARCHAR(100) NOT NULL,
    colour_type VARCHAR(20) NOT NULL
        CHECK (colour_type IN ('single', 'mixed')),

    colour_1 VARCHAR(50) NOT NULL,
    colour_2 VARCHAR(50),

    CHECK (
        (colour_type = 'single' AND colour_2 IS NULL)
        OR
        (colour_type = 'mixed' AND colour_2 IS NOT NULL)
    )
);

-- 5. ACCESSORY DETAILS
CREATE TABLE IF NOT EXISTS accessory_details (
    item_id INTEGER PRIMARY KEY
        REFERENCES inventory_items(item_id)
        ON DELETE CASCADE,

    accessory_type VARCHAR(50) NOT NULL
        CHECK (
            accessory_type IN (
                'clasp', 'magnet', 'ring', 'base_leather'
            )
        ),

    material VARCHAR(100),
    colour VARCHAR(50),
    size VARCHAR(50),
    specification TEXT
);

-- 6. TOOL DETAILS
CREATE TABLE IF NOT EXISTS tool_details (
    item_id INTEGER PRIMARY KEY
        REFERENCES inventory_items(item_id)
        ON DELETE CASCADE,

    tool_type VARCHAR(100) NOT NULL,
    condition VARCHAR(20) NOT NULL
        CHECK (
            condition IN (
                'new', 'good', 'fair', 'damaged', 'unusable'
            )
        )
);

-- 7. STOCK TRANSACTIONS
CREATE TABLE IF NOT EXISTS stock_transactions (
    transaction_id SERIAL PRIMARY KEY,

    item_id INTEGER NOT NULL
        REFERENCES inventory_items(item_id),

    user_id INTEGER
        REFERENCES users(user_id),

    movement_type VARCHAR(20) NOT NULL
        CHECK (
            movement_type IN (
                'stock_in', 'stock_out', 'adjustment'
            )
        ),

    quantity NUMERIC(12,2) NOT NULL
        CHECK (quantity > 0),

    unit_cost NUMERIC(12,2),
    notes TEXT,

    transaction_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 8. INDEXES
CREATE INDEX IF NOT EXISTS idx_inventory_category
ON inventory_items(category);

CREATE INDEX IF NOT EXISTS idx_yarn_type
ON yarn_details(yarn_type);

CREATE INDEX IF NOT EXISTS idx_accessory_type
ON accessory_details(accessory_type);

CREATE INDEX IF NOT EXISTS idx_stock_item
ON stock_transactions(item_id);

CREATE INDEX IF NOT EXISTS idx_stock_date
ON stock_transactions(transaction_date);
