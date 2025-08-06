-- Active: 1754364188002@@hopper.proxy.rlwy.net@40551@hostel_management
CREATE DATABASE hostel_management;

SELECT DATABASE();

USE hostel_management_test;

SHOW TABLES;

SELECT * FROM Students;

SELECT * FROM `Bookings`;

CREATE TABLE Students (
    student_id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    email_address VARCHAR(100) UNIQUE NOT NULL,
    mobile_number VARCHAR(15) UNIQUE NOT NULL,
    Registration_number VARCHAR(20) UNIQUE NOT NULL,
    Branch ENUM(
        'CSE',
        'ECE',
        'EEE',
        'MECH',
        'CIVIL',
        'IT'
    ) NOT NULL,
    Year ENUM('1', '2', '3', '4') NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
# -- Today's Change
ALTER TABLE Students DROP INDEX Registration_number;
#-

ALTER TABLE Students
ADD COLUMN gender ENUM('Male', 'Female') NOT NULL;

CREATE TABLE Admins (
    admin_id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    email_address VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(50) DEFAULT 'admin', -- e.g., 'super_admin', 'warden'
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

SELECT * FROM Admins;

SELECT * FROM Students;

-- Add this table to your existing database
-- Run this in MySQL Workbench

USE hostel_management;

-- Create PayU transactions table to track payment gateway transactions
CREATE TABLE PayU_Transactions (
    transaction_id VARCHAR(50) PRIMARY KEY,
    booking_id VARCHAR(36) NOT NULL,
    student_id INT NOT NULL,
    payu_txnid VARCHAR(100) UNIQUE NOT NULL,
    payu_mihpayid VARCHAR(100),
    amount DECIMAL(10, 2) NOT NULL,
    status ENUM(
        'initiated',
        'success',
        'failure',
        'pending',
        'cancelled',
        'refunded'
    ) NOT NULL DEFAULT 'initiated',
    gateway_response JSON,
    hash_verified BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (booking_id) REFERENCES Bookings (booking_id) ON DELETE CASCADE,
    FOREIGN KEY (student_id) REFERENCES Students (student_id) ON DELETE CASCADE,
    INDEX idx_booking_id (booking_id),
    INDEX idx_student_id (student_id),
    INDEX idx_payu_txnid (payu_txnid),
    INDEX idx_status (status),
    INDEX idx_created_at (created_at)
);


SELECT * FROM PayU_Transactions;

-- Add indexes for better performance
CREATE INDEX idx_payu_transactions_status_date ON PayU_Transactions (status, created_at);

CREATE INDEX idx_payu_transactions_booking_status ON PayU_Transactions (booking_id, status);

-- Table to store all available facilities (e.g., AC, Wifi)
CREATE TABLE Facilities (
    facility_id VARCHAR(36) PRIMARY KEY,
    facility_name VARCHAR(100) NOT NULL UNIQUE
);

-- Table to store hostel rooms
CREATE TABLE Rooms (
    room_id VARCHAR(36) PRIMARY KEY,
    room_number VARCHAR(20) NOT NULL UNIQUE,
    floor ENUM(
        'GROUND',
        'FIRST',
        'SECOND',
        'THIRD',
        'FOURTH'
    ) NOT NULL,
    room_type ENUM(
        'Normal',
        'Deluxe',
        'Super Deluxe',
        'Ultra Deluxe'
    ) NOT NULL,
    total_cots INT NOT NULL,
    price_per_year DECIMAL(10, 2) NOT NULL,
    advance_amount DECIMAL(10, 2) NOT NULL DEFAULT 5000.00,
    gender_preference ENUM('Male', 'Female') NOT NULL,
    room_dimensions VARCHAR(50),
    description TEXT,
    status ENUM(
        'Active',
        'Inactive',
        'Under Maintenance'
    ) NOT NULL DEFAULT 'Active',
    layout_rows INT NOT NULL DEFAULT 1, -- The number of rows in the room layout grid
    layout_cols INT NOT NULL DEFAULT 4, -- The number of columns in the room layout grid
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Table to store individual cots within each room
CREATE TABLE Cots (
    cot_id VARCHAR(36) PRIMARY KEY,
    room_id VARCHAR(36) NOT NULL,
    cot_number INT NOT NULL, -- A friendly number for the cot (e.g., Cot 1, Cot 2)
    pos_x INT NOT NULL, -- The column position (e.g., 0, 1, 2)
    pos_y INT NOT NULL, -- The row position (e.g., 0, 1)
    status ENUM('Available', 'Occupied') NOT NULL DEFAULT 'Available',
    FOREIGN KEY (room_id) REFERENCES Rooms (room_id) ON DELETE CASCADE,
    UNIQUE (room_id, pos_x, pos_y) -- Ensures no two cots occupy the same spot in a room
);

-- Junction table to link rooms with their facilities (Many-to-Many)
CREATE TABLE RoomFacilities (
    room_id VARCHAR(36) NOT NULL,
    facility_id VARCHAR(36) NOT NULL,
    PRIMARY KEY (room_id, facility_id),
    FOREIGN KEY (room_id) REFERENCES Rooms (room_id) ON DELETE CASCADE,
    FOREIGN KEY (facility_id) REFERENCES Facilities (facility_id) ON DELETE CASCADE
);

-- Table to manage student bookings for specific cots
CREATE TABLE Bookings (
    booking_id VARCHAR(36) PRIMARY KEY,
    student_id INT NOT NULL,
    cot_id VARCHAR(36) NOT NULL UNIQUE, -- A cot can only have one active booking
    academic_year VARCHAR(20) NOT NULL,
    check_in_date DATE NOT NULL,
    check_out_date DATE NOT NULL,
    emergency_contact_name VARCHAR(100) NOT NULL,
    emergency_contact_mobile VARCHAR(15) NOT NULL,
    total_amount_paid DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    pending_balance DECIMAL(10, 2) NOT NULL,
    status ENUM(
        'Active',
        'Pending Check-in',
        'Completed',
        'Cancelled'
    ) NOT NULL DEFAULT 'Pending Check-in',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (student_id) REFERENCES Students (student_id) ON DELETE CASCADE,
    FOREIGN KEY (cot_id) REFERENCES Cots (cot_id) ON DELETE RESTRICT -- Prevents deleting a cot that is part of a booking
);
# --Changed Today
ALTER TABLE Bookings DROP COLUMN check_out_date;

ALTER TABLE Bookings
MODIFY COLUMN status VARCHAR(20) NOT NULL DEFAULT 'Allotted';
#--

SELECT * FROM `Bookings`;
-- Table to track all payments related to a booking
CREATE TABLE Payments (
    payment_id VARCHAR(36) PRIMARY KEY,
    booking_id VARCHAR(36) NOT NULL,
    receipt_number VARCHAR(50) NOT NULL UNIQUE,
    amount DECIMAL(10, 2) NOT NULL,
    payment_type ENUM(
        'Advance',
        'Full Payment',
        'Partial Payment',
        'Refund'
    ) NOT NULL,
    payment_method ENUM(
        'Cash',
        'Bank Transfer',
        'Online Payment',
        'Cheque'
    ) NOT NULL,
    received_date DATETIME NOT NULL,
    notes TEXT,
    status ENUM(
        'Successful',
        'Pending',
        'Failed'
    ) NOT NULL DEFAULT 'Successful',
    FOREIGN KEY (booking_id) REFERENCES Bookings (booking_id) ON DELETE CASCADE
);
#-- Changed Today
ALTER TABLE Payments
MODIFY COLUMN status ENUM(
    'Successful',
    'Pending',
    'Failed'
) NOT NULL DEFAULT 'Pending';

# --

SELECT * FROM Bookings;

-- -----------------------------------------------------
-- NEW Table `PayU_Transactions`
-- -----------------------------------------------------
CREATE TABLE IF NOT EXISTS PayU_Transactions (
    transaction_id VARCHAR(50) PRIMARY KEY,
    booking_id VARCHAR(36) NOT NULL,
    student_id INT NOT NULL,
    payu_txnid VARCHAR(100) UNIQUE NOT NULL,
    payu_mihpayid VARCHAR(100),
    amount DECIMAL(10, 2) NOT NULL,
    status ENUM(
        'initiated',
        'success',
        'failure',
        'pending',
        'cancelled',
        'refunded'
    ) NOT NULL DEFAULT 'initiated',
    gateway_response JSON,
    hash_verified BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (booking_id) REFERENCES Bookings (booking_id) ON DELETE CASCADE,
    FOREIGN KEY (student_id) REFERENCES Students (student_id) ON DELETE CASCADE,
    INDEX idx_booking_id (booking_id),
    INDEX idx_student_id (student_id),
    INDEX idx_payu_txnid (payu_txnid),
    INDEX idx_status (status),
    INDEX idx_created_at (created_at)
);

SELECT * FROM Bookings;

SELECT * FROM Payments;

-- You can pre-populate the Facilities table with some common options
INSERT INTO
    Facilities (facility_id, facility_name)
VALUES (UUID(), 'Fan'),
    (UUID(), 'AC'),
    (UUID(), 'Wifi'),
    (UUID(), 'Geyser'),
    (UUID(), 'Attached Bathroom'),
    (UUID(), 'Refrigerator');

INSERT INTO
    Facilities (facility_id, facility_name)
VALUES
    (UUID(), 'Study Desk'),
    (UUID(), 'Wardrobe'),
    (UUID(), 'Balcony');
--- A1 ROOM INSERTION ---
-- Step 1: Create a variable to hold the new room's unique ID
SET @new_room_id = UUID();

-- Step 2: Insert the new room's details into the Rooms table
INSERT INTO
    Rooms (
        room_id,
        room_number,
        floor,
        room_type,
        total_cots,
        price_per_year,
        gender_preference,
        layout_rows,
        layout_cols
    )
VALUES (
        @new_room_id,
        'A1',
        'GROUND',
        'Deluxe',
        4,
        25000.00,
        'Male',
        4,
        1
    );

-- Step 3: Insert the four cots with their specific positions, linking them to the new room
INSERT INTO
    Cots (
        cot_id,
        room_id,
        cot_number,
        pos_x,
        pos_y
    )
VALUES (UUID(), @new_room_id, 1, 0, 0), -- Cot 1 at row 0, col 0
    (UUID(), @new_room_id, 2, 0, 1), -- Cot 2 at row 1, col 0
    (UUID(), @new_room_id, 3, 0, 2), -- Cot 3 at row 2, col 0
    (UUID(), @new_room_id, 4, 0, 3);
-- Cot 4 at row 3, col 0

-- Step 1: Create a variable for the new room's ID
SET @room_a2_id = UUID();

-- Step 2: Insert the new room's details into the Rooms table
INSERT INTO
    Rooms (
        room_id,
        room_number,
        floor,
        room_type,
        total_cots,
        price_per_year,
        gender_preference,
        layout_rows,
        layout_cols
    )
VALUES (
        @room_a2_id,
        'A2',
        'GROUND',
        'Deluxe',
        3,
        25000.00,
        'Male',
        3,
        1
    );

-- Step 3: Insert the three cots with their specific positions
INSERT INTO
    Cots (
        cot_id,
        room_id,
        cot_number,
        pos_x,
        pos_y
    )
VALUES (UUID(), @room_a2_id, 1, 0, 0), -- Cot 1 at row 0, col 0
    (UUID(), @room_a2_id, 2, 0, 1), -- Cot 2 at row 1, col 0
    (UUID(), @room_a2_id, 3, 0, 2);
-- Cot 3 at row 2, col 0

-- --- Room A3 ---
SET @room_a3_id = UUID();

INSERT INTO
    Rooms (
        room_id,
        room_number,
        floor,
        room_type,
        total_cots,
        price_per_year,
        gender_preference,
        layout_rows,
        layout_cols
    )
VALUES (
        @room_a3_id,
        'A3',
        'GROUND',
        'Deluxe',
        3,
        25000.00,
        'Male',
        3,
        1
    );

INSERT INTO
    Cots (
        cot_id,
        room_id,
        cot_number,
        pos_x,
        pos_y
    )
VALUES (UUID(), @room_a3_id, 1, 0, 0),
    (UUID(), @room_a3_id, 2, 0, 1),
    (UUID(), @room_a3_id, 3, 0, 2);

-- --- Room A4 ---
SET @room_a4_id = UUID();

INSERT INTO
    Rooms (
        room_id,
        room_number,
        floor,
        room_type,
        total_cots,
        price_per_year,
        gender_preference,
        layout_rows,
        layout_cols
    )
VALUES (
        @room_a4_id,
        'A4',
        'GROUND',
        'Deluxe',
        3,
        25000.00,
        'Male',
        3,
        1
    );

INSERT INTO
    Cots (
        cot_id,
        room_id,
        cot_number,
        pos_x,
        pos_y
    )
VALUES (UUID(), @room_a4_id, 1, 0, 0),
    (UUID(), @room_a4_id, 2, 0, 1),
    (UUID(), @room_a4_id, 3, 0, 2);

-- --- Room A5 ---
SET @room_a5_id = UUID();

INSERT INTO
    Rooms (
        room_id,
        room_number,
        floor,
        room_type,
        total_cots,
        price_per_year,
        gender_preference,
        layout_rows,
        layout_cols
    )
VALUES (
        @room_a5_id,
        'A5',
        'GROUND',
        'Deluxe',
        3,
        25000.00,
        'Male',
        3,
        1
    );

INSERT INTO
    Cots (
        cot_id,
        room_id,
        cot_number,
        pos_x,
        pos_y
    )
VALUES (UUID(), @room_a5_id, 1, 0, 0),
    (UUID(), @room_a5_id, 2, 0, 1),
    (UUID(), @room_a5_id, 3, 0, 2);

-- Step 1: Create a variable for the new room's ID
SET @room_a7_id = UUID();

-- Step 2: Insert the new room's details into the Rooms table
INSERT INTO
    Rooms (
        room_id,
        room_number,
        floor,
        room_type,
        total_cots,
        price_per_year,
        gender_preference,
        layout_rows,
        layout_cols
    )
VALUES (
        @room_a7_id,
        'A7',
        'GROUND',
        'Deluxe',
        4,
        25000.00,
        'Male',
        4,
        1
    );

-- Step 3: Insert the four cots with their specific positions
INSERT INTO
    Cots (
        cot_id,
        room_id,
        cot_number,
        pos_x,
        pos_y
    )
VALUES (UUID(), @room_a7_id, 1, 0, 0), -- Cot 1 at row 0, col 0
    (UUID(), @room_a7_id, 2, 0, 1), -- Cot 2 at row 1, col 0
    (UUID(), @room_a7_id, 3, 0, 2), -- Cot 3 at row 2, col 0
    (UUID(), @room_a7_id, 4, 0, 3);
-- Cot 4 at row 3, col 0

-- --- Room A9 ---
SET @room_a9_id = UUID();

INSERT INTO
    Rooms (
        room_id,
        room_number,
        floor,
        room_type,
        total_cots,
        price_per_year,
        gender_preference,
        layout_rows,
        layout_cols
    )
VALUES (
        @room_a9_id,
        'A9',
        'GROUND',
        'Deluxe',
        3,
        25000.00,
        'Male',
        3,
        1
    );

INSERT INTO
    Cots (
        cot_id,
        room_id,
        cot_number,
        pos_x,
        pos_y
    )
VALUES (UUID(), @room_a9_id, 1, 0, 0),
    (UUID(), @room_a9_id, 2, 0, 1),
    (UUID(), @room_a9_id, 3, 0, 2);

-- --- Room A10 ---
SET @room_a10_id = UUID();

INSERT INTO
    Rooms (
        room_id,
        room_number,
        floor,
        room_type,
        total_cots,
        price_per_year,
        gender_preference,
        layout_rows,
        layout_cols
    )
VALUES (
        @room_a10_id,
        'A10',
        'GROUND',
        'Deluxe',
        3,
        25000.00,
        'Male',
        3,
        1
    );

INSERT INTO
    Cots (
        cot_id,
        room_id,
        cot_number,
        pos_x,
        pos_y
    )
VALUES (UUID(), @room_a10_id, 1, 0, 0),
    (UUID(), @room_a10_id, 2, 0, 1),
    (UUID(), @room_a10_id, 3, 0, 2);

-- --- Room A11 ---
SET @room_a11_id = UUID();

INSERT INTO
    Rooms (
        room_id,
        room_number,
        floor,
        room_type,
        total_cots,
        price_per_year,
        gender_preference,
        layout_rows,
        layout_cols
    )
VALUES (
        @room_a11_id,
        'A11',
        'GROUND',
        'Deluxe',
        3,
        25000.00,
        'Male',
        3,
        1
    );

INSERT INTO
    Cots (
        cot_id,
        room_id,
        cot_number,
        pos_x,
        pos_y
    )
VALUES (UUID(), @room_a11_id, 1, 0, 0),
    (UUID(), @room_a11_id, 2, 0, 1),
    (UUID(), @room_a11_id, 3, 0, 2);

-- Step 1: Create a variable for the new room's ID
SET @room_a12_id = UUID();

-- Step 2: Insert the new room's details into the Rooms table
INSERT INTO
    Rooms (
        room_id,
        room_number,
        floor,
        room_type,
        total_cots,
        price_per_year,
        gender_preference,
        layout_rows,
        layout_cols
    )
VALUES (
        @room_a12_id,
        'A12',
        'GROUND',
        'Deluxe',
        4,
        25000.00,
        'Male',
        4,
        1
    );

-- Step 3: Insert the four cots with their specific positions
INSERT INTO
    Cots (
        cot_id,
        room_id,
        cot_number,
        pos_x,
        pos_y
    )
VALUES (UUID(), @room_a12_id, 1, 0, 0), -- Cot 1 at row 0, col 0
    (UUID(), @room_a12_id, 2, 0, 1), -- Cot 2 at row 1, col 0
    (UUID(), @room_a12_id, 3, 0, 2), -- Cot 3 at row 2, col 0
    (UUID(), @room_a12_id, 4, 0, 3);
-- Cot 4 at row 3, col 0
-- Ground Floor Finished--

# --- First Floor Rooms ---
-- Step 1: Create a variable for the new room's ID
SET @room_b1_id = UUID();

-- Step 2: Insert the new room's details into the Rooms table
INSERT INTO
    Rooms (
        room_id,
        room_number,
        floor,
        room_type,
        total_cots,
        price_per_year,
        gender_preference,
        layout_rows,
        layout_cols
    )
VALUES (
        @room_b1_id,
        'B1',
        'FIRST',
        'NORMAL',
        10,
        25000.00,
        'Male',
        2,
        5
    );

-- Step 3: Insert the ten cots with their specific positions based on the 2x5 grid
INSERT INTO
    Cots (
        cot_id,
        room_id,
        cot_number,
        pos_x,
        pos_y
    )
VALUES
    -- Top Row
    (UUID(), @room_b1_id, 1, 0, 0),
    (UUID(), @room_b1_id, 2, 1, 0),
    (UUID(), @room_b1_id, 3, 2, 0),
    (UUID(), @room_b1_id, 4, 3, 0),
    (UUID(), @room_b1_id, 5, 4, 0),
    -- Bottom Row
    (UUID(), @room_b1_id, 6, 0, 1),
    (UUID(), @room_b1_id, 7, 1, 1),
    (UUID(), @room_b1_id, 8, 2, 1),
    (UUID(), @room_b1_id, 9, 3, 1),
    (UUID(), @room_b1_id, 10, 4, 1);

-- Step 1: Create a variable for the new room's ID
SET @room_b2_id = UUID();

-- Step 2: Insert the new room's details into the Rooms table
INSERT INTO
    Rooms (
        room_id,
        room_number,
        floor,
        room_type,
        total_cots,
        price_per_year,
        gender_preference,
        layout_rows,
        layout_cols
    )
VALUES (
        @room_b2_id,
        'B2',
        'FIRST',
        'NORMAL',
        11,
        25000.00,
        'Male',
        2,
        6
    );

-- Step 3: Insert the eleven cots with their specific positions
INSERT INTO
    Cots (
        cot_id,
        room_id,
        cot_number,
        pos_x,
        pos_y
    )
VALUES
    -- Top Row (6 cots)
    (UUID(), @room_b2_id, 1, 0, 0),
    (UUID(), @room_b2_id, 2, 1, 0),
    (UUID(), @room_b2_id, 3, 2, 0),
    (UUID(), @room_b2_id, 4, 3, 0),
    (UUID(), @room_b2_id, 5, 4, 0),
    (UUID(), @room_b2_id, 6, 5, 0),
    -- Bottom Row (5 cots, indented)
    (UUID(), @room_b2_id, 7, 1, 1),
    (UUID(), @room_b2_id, 8, 2, 1),
    (UUID(), @room_b2_id, 9, 3, 1),
    (UUID(), @room_b2_id, 10, 4, 1),
    (UUID(), @room_b2_id, 11, 5, 1);

-- Step 1: Create a variable for the new room's ID
SET @room_b3_id = UUID();

-- Step 2: Insert the new room's details into the Rooms table
INSERT INTO
    Rooms (
        room_id,
        room_number,
        floor,
        room_type,
        total_cots,
        price_per_year,
        gender_preference,
        layout_rows,
        layout_cols
    )
VALUES (
        @room_b3_id,
        'B3',
        'FIRST',
        'NORMAL',
        10,
        25000.00,
        'Male',
        2,
        5
    );

-- Step 3: Insert the ten cots with their specific positions
INSERT INTO
    Cots (
        cot_id,
        room_id,
        cot_number,
        pos_x,
        pos_y
    )
VALUES
    -- Top Row
    (UUID(), @room_b3_id, 1, 0, 0),
    (UUID(), @room_b3_id, 2, 1, 0),
    (UUID(), @room_b3_id, 3, 2, 0),
    (UUID(), @room_b3_id, 4, 3, 0),
    (UUID(), @room_b3_id, 5, 4, 0),
    -- Bottom Row
    (UUID(), @room_b3_id, 6, 0, 1),
    (UUID(), @room_b3_id, 7, 1, 1),
    (UUID(), @room_b3_id, 8, 2, 1),
    (UUID(), @room_b3_id, 9, 3, 1),
    (UUID(), @room_b3_id, 10, 4, 1);

-- Step 1: Create a variable for the new room's ID
SET @room_b4_id = UUID();

-- Step 2: Insert the new room's details into the Rooms table
INSERT INTO
    Rooms (
        room_id,
        room_number,
        floor,
        room_type,
        total_cots,
        price_per_year,
        gender_preference,
        layout_rows,
        layout_cols
    )
VALUES (
        @room_b4_id,
        'B4',
        'FIRST',
        'NORMAL',
        16,
        25000.00,
        'Male',
        8,
        2
    );

-- Step 3: Insert the sixteen cots with their specific positions
INSERT INTO
    Cots (
        cot_id,
        room_id,
        cot_number,
        pos_x,
        pos_y
    )
VALUES
    -- Bottom Section
    (UUID(), @room_b4_id, 1, 0, 7),
    (UUID(), @room_b4_id, 2, 0, 6),
    (UUID(), @room_b4_id, 3, 0, 5),
    (UUID(), @room_b4_id, 4, 0, 4),
    (UUID(), @room_b4_id, 5, 1, 4),
    (UUID(), @room_b4_id, 6, 1, 5),
    (UUID(), @room_b4_id, 7, 1, 6),
    (UUID(), @room_b4_id, 8, 1, 7),
    -- Top Section
    (UUID(), @room_b4_id, 9, 1, 3),
    (UUID(), @room_b4_id, 10, 1, 2),
    (UUID(), @room_b4_id, 11, 1, 1),
    (UUID(), @room_b4_id, 12, 1, 0),
    (UUID(), @room_b4_id, 13, 0, 0),
    (UUID(), @room_b4_id, 14, 0, 1),
    (UUID(), @room_b4_id, 15, 0, 2),
    (UUID(), @room_b4_id, 16, 0, 3);

-- Step 1: Create a variable for the new room's ID
SET @room_b5_id = UUID();

-- Step 2: Insert the new room's details into the Rooms table
INSERT INTO
    Rooms (
        room_id,
        room_number,
        floor,
        room_type,
        total_cots,
        price_per_year,
        gender_preference,
        layout_rows,
        layout_cols
    )
VALUES (
        @room_b5_id,
        'B5',
        'FIRST',
        'NORMAL',
        12,
        25000.00,
        'Male',
        4,
        3
    );

-- Step 3: Insert the twelve cots with their specific positions
INSERT INTO
    Cots (
        cot_id,
        room_id,
        cot_number,
        pos_x,
        pos_y
    )
VALUES
    -- First Column
    (UUID(), @room_b5_id, 1, 0, 0),
    (UUID(), @room_b5_id, 2, 0, 1),
    (UUID(), @room_b5_id, 3, 0, 2),
    (UUID(), @room_b5_id, 4, 0, 3),
    -- Second Column
    (UUID(), @room_b5_id, 5, 1, 0),
    (UUID(), @room_b5_id, 6, 1, 1),
    (UUID(), @room_b5_id, 7, 1, 2),
    (UUID(), @room_b5_id, 8, 1, 3),
    -- Third Column
    (UUID(), @room_b5_id, 9, 2, 0),
    (UUID(), @room_b5_id, 10, 2, 1),
    (UUID(), @room_b5_id, 11, 2, 2),
    (UUID(), @room_b5_id, 12, 2, 3);

-- Step 1: Create a variable for the new room's ID
SET @room_b6_id = UUID();

-- Step 2: Insert the new room's details into the Rooms table
INSERT INTO
    Rooms (
        room_id,
        room_number,
        floor,
        room_type,
        total_cots,
        price_per_year,
        gender_preference,
        layout_rows,
        layout_cols
    )
VALUES (
        @room_b6_id,
        'B6',
        'FIRST',
        'NORMAL',
        7,
        25000.00,
        'Male',
        4,
        2
    );

-- Step 3: Insert the seven cots with their specific positions
INSERT INTO
    Cots (
        cot_id,
        room_id,
        cot_number,
        pos_x,
        pos_y
    )
VALUES
    -- Left Column
    (UUID(), @room_b6_id, 1, 0, 0),
    (UUID(), @room_b6_id, 2, 0, 1),
    (UUID(), @room_b6_id, 3, 0, 2),
    (UUID(), @room_b6_id, 4, 0, 3),
    -- Right Column
    (UUID(), @room_b6_id, 5, 1, 1),
    (UUID(), @room_b6_id, 6, 1, 2),
    (UUID(), @room_b6_id, 7, 1, 3);

-- Step 1: Create a variable for the new room's ID
SET @room_c1_id = UUID();

-- Step 2: Insert the new room's details into the Rooms table
INSERT INTO
    Rooms (
        room_id,
        room_number,
        floor,
        room_type,
        total_cots,
        price_per_year,
        gender_preference,
        layout_rows,
        layout_cols
    )
VALUES (
        @room_c1_id,
        'C1',
        'SECOND',
        'NORMAL',
        9,
        25000.00,
        'Male',
        3,
        6
    );

-- Step 3: Insert the eight cots with their specific positions
INSERT INTO
    Cots (
        cot_id,
        room_id,
        cot_number,
        pos_x,
        pos_y
    )
VALUES
    -- Top-left group
    (UUID(), @room_c1_id, 1, 0, 0),
    (UUID(), @room_c1_id, 2, 1, 0),
    (UUID(), @room_c1_id, 3, 2, 0),
    (UUID(), @room_c1_id, 4, 3, 0),
    -- Top-right group
    (UUID(), @room_c1_id, 5, 4, 0),
    (UUID(), @room_c1_id, 6, 5, 0),
    -- Middle-right group
    (UUID(), @room_c1_id, 7, 4, 1),
    (UUID(), @room_c1_id, 8, 5, 1),
    -- Bottom-right cot
    (UUID(), @room_c1_id, 9, 4, 2);

-- Step 1: Create a variable for the new room's ID
SET @room_c2_id = UUID();

-- Step 2: Insert the new room's details into the Rooms table
INSERT INTO
    Rooms (
        room_id,
        room_number,
        floor,
        room_type,
        total_cots,
        price_per_year,
        gender_preference,
        layout_rows,
        layout_cols
    )
VALUES (
        @room_c2_id,
        'C2',
        'SECOND',
        'NORMAL',
        10,
        25000.00,
        'Male',
        4,
        3
    );

-- Step 3: Insert the ten cots with their specific positions
INSERT INTO
    Cots (
        cot_id,
        room_id,
        cot_number,
        pos_x,
        pos_y
    )
VALUES
    -- Left Column
    (UUID(), @room_c2_id, 1, 0, 0),
    (UUID(), @room_c2_id, 2, 0, 1),
    (UUID(), @room_c2_id, 3, 0, 2),
    (UUID(), @room_c2_id, 4, 0, 3),
    -- Middle Column
    (UUID(), @room_c2_id, 5, 1, 0),
    (UUID(), @room_c2_id, 6, 1, 1),
    (UUID(), @room_c2_id, 7, 1, 2),
    (UUID(), @room_c2_id, 10, 1, 3), -- Assumed position for the 10th cot
    -- Right Column
    (UUID(), @room_c2_id, 8, 2, 0),
    (UUID(), @room_c2_id, 9, 2, 3);

-- Step 1: Create a variable for the new room's ID
SET @room_c3_id = UUID();

-- Step 2: Insert the new room's details into the Rooms table
INSERT INTO
    Rooms (
        room_id,
        room_number,
        floor,
        room_type,
        total_cots,
        price_per_year,
        gender_preference,
        layout_rows,
        layout_cols
    )
VALUES (
        @room_c3_id,
        'C3',
        'SECOND',
        'NORMAL',
        10,
        25000.00,
        'Male',
        2,
        5
    );

-- Step 3: Insert the ten cots with their specific positions
INSERT INTO
    Cots (
        cot_id,
        room_id,
        cot_number,
        pos_x,
        pos_y
    )
VALUES
    -- Top Row
    (UUID(), @room_c3_id, 1, 0, 0),
    (UUID(), @room_c3_id, 2, 1, 0),
    (UUID(), @room_c3_id, 3, 2, 0),
    (UUID(), @room_c3_id, 4, 3, 0),
    (UUID(), @room_c3_id, 5, 4, 0),
    -- Bottom Row
    (UUID(), @room_c3_id, 6, 0, 1),
    (UUID(), @room_c3_id, 7, 1, 1),
    (UUID(), @room_c3_id, 8, 2, 1),
    (UUID(), @room_c3_id, 9, 3, 1),
    (UUID(), @room_c3_id, 10, 4, 1);

-- --- Room C4 ---
SET @room_c4_id = UUID();

INSERT INTO
    Rooms (
        room_id,
        room_number,
        floor,
        room_type,
        total_cots,
        price_per_year,
        gender_preference,
        layout_rows,
        layout_cols
    )
VALUES (
        @room_c4_id,
        'C4',
        'SECOND',
        'NORMAL',
        8,
        25000.00,
        'Male',
        4,
        2
    );

INSERT INTO
    Cots (
        cot_id,
        room_id,
        cot_number,
        pos_x,
        pos_y
    )
VALUES (UUID(), @room_c4_id, 1, 0, 0),
    (UUID(), @room_c4_id, 2, 0, 1),
    (UUID(), @room_c4_id, 3, 0, 2),
    (UUID(), @room_c4_id, 4, 0, 3),
    (UUID(), @room_c4_id, 5, 1, 0),
    (UUID(), @room_c4_id, 6, 1, 1),
    (UUID(), @room_c4_id, 7, 1, 2),
    (UUID(), @room_c4_id, 8, 1, 3);

-- --- Room C5 ---
SET @room_c5_id = UUID();

INSERT INTO
    Rooms (
        room_id,
        room_number,
        floor,
        room_type,
        total_cots,
        price_per_year,
        gender_preference,
        layout_rows,
        layout_cols
    )
VALUES (
        @room_c5_id,
        'C5',
        'SECOND',
        'NORMAL',
        8,
        25000.00,
        'Male',
        4,
        2
    );

INSERT INTO
    Cots (
        cot_id,
        room_id,
        cot_number,
        pos_x,
        pos_y
    )
VALUES (UUID(), @room_c5_id, 1, 0, 0),
    (UUID(), @room_c5_id, 2, 0, 1),
    (UUID(), @room_c5_id, 3, 0, 2),
    (UUID(), @room_c5_id, 4, 0, 3),
    (UUID(), @room_c5_id, 5, 1, 0),
    (UUID(), @room_c5_id, 6, 1, 1),
    (UUID(), @room_c5_id, 7, 1, 2),
    (UUID(), @room_c5_id, 8, 1, 3);

-- --- Room C6 ---
SET @room_c6_id = UUID();

INSERT INTO
    Rooms (
        room_id,
        room_number,
        floor,
        room_type,
        total_cots,
        price_per_year,
        gender_preference,
        layout_rows,
        layout_cols
    )
VALUES (
        @room_c6_id,
        'C6',
        'SECOND',
        'NORMAL',
        8,
        25000.00,
        'Male',
        4,
        2
    );

INSERT INTO
    Cots (
        cot_id,
        room_id,
        cot_number,
        pos_x,
        pos_y
    )
VALUES (UUID(), @room_c6_id, 1, 0, 0),
    (UUID(), @room_c6_id, 2, 0, 1),
    (UUID(), @room_c6_id, 3, 0, 2),
    (UUID(), @room_c6_id, 4, 0, 3),
    (UUID(), @room_c6_id, 5, 1, 0),
    (UUID(), @room_c6_id, 6, 1, 1),
    (UUID(), @room_c6_id, 7, 1, 2),
    (UUID(), @room_c6_id, 8, 1, 3);

-- Step 1: Create a variable for the new room's ID
SET @room_c7_id = UUID();

-- Step 2: Insert the new room's details into the Rooms table
INSERT INTO
    Rooms (
        room_id,
        room_number,
        floor,
        room_type,
        total_cots,
        price_per_year,
        gender_preference,
        layout_rows,
        layout_cols
    )
VALUES (
        @room_c7_id,
        'C7',
        'SECOND',
        'NORMAL',
        12,
        25000.00,
        'Male',
        4,
        3
    );

-- Step 3: Insert the twelve cots with their specific positions
INSERT INTO
    Cots (
        cot_id,
        room_id,
        cot_number,
        pos_x,
        pos_y
    )
VALUES
    -- First Column
    (UUID(), @room_c7_id, 1, 0, 0),
    (UUID(), @room_c7_id, 2, 0, 1),
    (UUID(), @room_c7_id, 3, 0, 2),
    (UUID(), @room_c7_id, 4, 0, 3),
    -- Second Column
    (UUID(), @room_c7_id, 5, 1, 0),
    (UUID(), @room_c7_id, 6, 1, 1),
    (UUID(), @room_c7_id, 7, 1, 2),
    (UUID(), @room_c7_id, 8, 1, 3),
    -- Third Column
    (UUID(), @room_c7_id, 9, 2, 0),
    (UUID(), @room_c7_id, 10, 2, 1),
    (UUID(), @room_c7_id, 11, 2, 2),
    (UUID(), @room_c7_id, 12, 2, 3);

SELECT * FROM Rooms;

SHOW TABLES;