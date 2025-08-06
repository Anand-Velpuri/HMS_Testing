import json
from datetime import datetime
import mysql.connector
from contextlib import contextmanager
import logging
from datetime import date, timedelta, datetime
import uuid
from logging_setup import setup_logger
from config import settings


logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
# logger = logging.getLogger('db_helper') # remove this if you don't want to log in terminal
logger = setup_logger('db_helper') # this is for logging to a file

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "jyoshiprasanna", # Replace with your MySQL root password
    "database": "hostel_management_test" # The database we created
}



@contextmanager
def get_db_cursor(commit=False):
    """
    Context manager for handling database connections and cursors.
    Now includes proper transaction handling.
    """
    try:
        connection = mysql.connector.connect(**DB_CONFIG)
        if commit:
            connection.start_transaction()
        cursor = connection.cursor(dictionary=True)
        yield cursor
    except mysql.connector.Error as err:
        print(f"Database Error: {err}")
        if 'connection' in locals() and connection.is_connected() and commit:
            connection.rollback()
            print("Transaction rolled back due to error.")
        yield None
    finally:
        if 'connection' in locals() and connection.is_connected():
            if commit:
                connection.commit()
            cursor.close()
            connection.close()



# ==============================================================================
# PAYU PAYMENT GATEWAY FUNCTIONS
# ==============================================================================

def create_payu_transaction(transaction_data: dict):
    """Creates a new PayU transaction record."""
    logger.info(f"Creating PayU transaction: {transaction_data.get('payu_txnid')}")
    with get_db_cursor(commit=True) as cursor:
        if cursor is None: return None
        try:
            transaction_id = str(uuid.uuid4())
            query = "INSERT INTO PayU_Transactions (transaction_id, booking_id, student_id, payu_txnid, amount, status, gateway_response, hash_verified) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)"
            cursor.execute(query, (
                transaction_id,
                transaction_data['booking_id'],
                transaction_data['student_id'], 
                transaction_data['payu_txnid'],
                transaction_data['amount'],
                transaction_data.get('status', 'initiated'),
                json.dumps(transaction_data.get('gateway_response', {})),
                transaction_data.get('hash_verified', False)
            ))
            return transaction_id
        except mysql.connector.Error as err:
            logger.error(f"Error creating PayU transaction: {err}")
            return None

def update_payu_transaction(payu_txnid: str, update_data: dict):
    """Updates a PayU transaction with payment response."""
    logger.info(f"Updating PayU transaction: {payu_txnid}")
    with get_db_cursor(commit=True) as cursor:
        if cursor is None: return False
        try:
            update_fields = []
            values = []
            if 'status' in update_data:
                update_fields.append("status = %s")
                values.append(update_data['status'])
            if 'payu_mihpayid' in update_data:
                update_fields.append("payu_mihpayid = %s") 
                values.append(update_data['payu_mihpayid'])
            if 'gateway_response' in update_data:
                update_fields.append("gateway_response = %s")
                values.append(json.dumps(update_data['gateway_response']))
            if 'hash_verified' in update_data:
                update_fields.append("hash_verified = %s")
                values.append(update_data['hash_verified'])
            
            if not update_fields: return False
                
            query = f"UPDATE PayU_Transactions SET {', '.join(update_fields)} WHERE payu_txnid = %s"
            values.append(payu_txnid)
            cursor.execute(query, tuple(values))
            return cursor.rowcount > 0
        except mysql.connector.Error as err:
            logger.error(f"Error updating PayU transaction: {err}")
            return False

def get_payu_transaction_by_txnid(payu_txnid: str):
    """Gets PayU transaction details by transaction ID."""
    logger.info(f"Fetching PayU transaction: {payu_txnid}")
    with get_db_cursor() as cursor:
        if cursor is None: return None
        query = "SELECT pt.*, b.booking_id, s.full_name, s.email_address FROM PayU_Transactions pt LEFT JOIN Bookings b ON pt.booking_id = b.booking_id LEFT JOIN Students s ON pt.student_id = s.student_id WHERE pt.payu_txnid = %s"
        cursor.execute(query, (payu_txnid,))
        result = cursor.fetchone()
        if result and result.get('gateway_response'):
            try:
                result['gateway_response'] = json.loads(result['gateway_response'])
            except (json.JSONDecodeError, TypeError):
                result['gateway_response'] = {}
        return result
    
def update_booking_payment_status(booking_id: str, payment_amount: float, transaction_id: str):
    """Updates booking payment status after successful PayU payment."""
    logger.info(f"Updating booking payment status for: {booking_id}")
    with get_db_cursor(commit=True) as cursor:
        if cursor is None: return False
        try:
            query = "UPDATE Bookings SET total_amount_paid = total_amount_paid + %s, pending_balance = pending_balance - %s WHERE booking_id = %s"
            cursor.execute(query, (payment_amount, payment_amount, booking_id))
            
            payment_id = str(uuid.uuid4())
            receipt_number = f"PAYU-{int(datetime.now().timestamp())}"
            payment_query = "INSERT INTO Payments (payment_id, booking_id, receipt_number, amount, payment_type, payment_method, received_date, notes, status) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)"
            cursor.execute(payment_query, (payment_id, booking_id, receipt_number, payment_amount, 'Partial Payment', 'Online Payment', datetime.now(), f'PayU Transaction ID: {transaction_id}', 'Successful'))
            return cursor.rowcount > 0
        except mysql.connector.Error as err:
            logger.error(f"Error updating booking payment status: {err}")
            return False
    

# def get_payu_transactions_by_booking(booking_id: str):
#     """Gets all PayU transactions for a specific booking."""
#     logger.info(f"Fetching PayU transactions for booking: {booking_id}")
#     with get_db_cursor() as cursor:
#         if cursor is None: 
#             return []
#         try:
#             query = """
#             SELECT * FROM PayU_Transactions 
#             WHERE booking_id = %s 
#             ORDER BY created_at DESC
#             """
#             cursor.execute(query, (booking_id,))
#             results = cursor.fetchall()
            
#             # Parse JSON gateway_response for each result
#             for result in results:
#                 if result.get('gateway_response'):
#                     try:
#                         result['gateway_response'] = json.loads(result['gateway_response'])
#                     except (json.JSONDecodeError, TypeError):
#                         result['gateway_response'] = {}
                        
#             return results
            
#         except mysql.connector.Error as err:
#             print(f"Error fetching PayU transactions for booking: {err}")
#             return []

# def get_payu_transactions_by_student(student_id: int):
#     """Gets all PayU transactions for a specific student."""
#     logger.info(f"Fetching PayU transactions for student: {student_id}")
#     with get_db_cursor() as cursor:
#         if cursor is None: 
#             return []
#         try:
#             query = """
#             SELECT pt.*, b.booking_id as booking_ref
#             FROM PayU_Transactions pt
#             LEFT JOIN Bookings b ON pt.booking_id = b.booking_id
#             WHERE pt.student_id = %s 
#             ORDER BY pt.created_at DESC
#             """
#             cursor.execute(query, (student_id,))
#             results = cursor.fetchall()
            
#             # Parse JSON gateway_response for each result
#             for result in results:
#                 if result.get('gateway_response'):
#                     try:
#                         result['gateway_response'] = json.loads(result['gateway_response'])
#                     except (json.JSONDecodeError, TypeError):
#                         result['gateway_response'] = {}
                        
#             return results
            
#         except mysql.connector.Error as err:
#             print(f"Error fetching PayU transactions for student: {err}")
#             return []

# def update_booking_payment_status(booking_id: str, payment_amount: float, transaction_id: str):
#     """Updates booking payment status after successful PayU payment."""
#     logger.info(f"Updating booking payment status: {booking_id}")
#     with get_db_cursor(commit=True) as cursor:
#         if cursor is None: 
#             return False
#         try:
#             # Update booking payment amounts
#             query = """
#             UPDATE Bookings 
#             SET total_amount_paid = total_amount_paid + %s,
#                 pending_balance = pending_balance - %s,
#                 status = CASE 
#                     WHEN pending_balance - %s <= 0 THEN 'Active'
#                     ELSE status 
#                 END
#             WHERE booking_id = %s
#             """
#             cursor.execute(query, (payment_amount, payment_amount, payment_amount, booking_id))
            
#             # Create payment record
#             payment_id = str(uuid.uuid4())
#             receipt_number = f"PAYU-{int(datetime.now().timestamp())}"
            
#             payment_query = """
#             INSERT INTO Payments 
#                 (payment_id, booking_id, receipt_number, amount, payment_type, 
#                  payment_method, received_date, notes, status)
#             VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
#             """
#             cursor.execute(payment_query, (
#                 payment_id, booking_id, receipt_number, payment_amount,
#                 'Online Payment', 'PayU Gateway', datetime.now(),
#                 f'PayU Transaction ID: {transaction_id}', 'Successful'
#             ))
            
#             return cursor.rowcount > 0
            
#         except mysql.connector.Error as err:
#             print(f"Error updating booking payment status: {err}")
#             return False


# ==============================================================================
# STUDENT TABLE FUNCTIONS
# ==============================================================================

def add_student(full_name, email, mobile, reg_no, branch, year, password_hash, gender):
    logger.info(f"Attempting to add student with email: {email}")
    """Inserts a new student record, including gender, into the Students table."""
    with get_db_cursor(commit=True) as cursor:
        if cursor is None: return "DB connection failed."
        query = """
        INSERT INTO Students 
            (full_name, email_address, mobile_number, Registration_number, 
             Branch, Year, password_hash, gender) 
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """
        cursor.execute(query, (full_name, email, mobile, reg_no, branch, year, password_hash, gender))
        return "Student added successfully."


def get_student_by_email(email):
    """Fetches a single student's details by their email address."""
    logger.info(f"Fetching student with email: {email}")
    with get_db_cursor() as cursor:
        if cursor is None: return None
        try:
            cursor.execute("SELECT * FROM Students WHERE email_address = %s", (email,))
            student = cursor.fetchone()
            return student
        except mysql.connector.Error as err:
            print(f"Error fetching student: {err}")
            return None

def get_student_by_id(student_id: int):
    """Fetches a single student's details by their primary key ID."""
    logger.info(f"Fetching student with ID: {student_id}")
    with get_db_cursor() as cursor:
        if cursor is None: return None
        try:
            cursor.execute("SELECT * FROM Students WHERE student_id = %s", (student_id,))
            student = cursor.fetchone()
            return student
        except mysql.connector.Error as err:
            print(f"Error fetching student by ID: {err}")
            return None

def get_all_students():
    """Fetches all records from the Students table."""
    logger.info("Fetching all students.")
    with get_db_cursor() as cursor:
        if cursor is None: return []
        try:
            cursor.execute("SELECT student_id, full_name, email_address, mobile_number, Registration_number, Branch, Year, gender FROM Students")
            students = cursor.fetchall()
            return students
        except mysql.connector.Error as err:
            print(f"Error fetching all students: {err}")
            return []

def update_student(student_id: int, student_data: dict):
    """
    Updates a student's record in the database.
    `student_data` is a dictionary of columns to update.
    """
    logger.info(f"Updating student with ID: {student_id}")
    with get_db_cursor(commit=True) as cursor:
        if cursor is None: return False
        
        # Dynamically build the SET part of the query
        set_clause = ", ".join([f"{key} = %s" for key in student_data.keys()])
        values = list(student_data.values())
        values.append(student_id)
        
        query = f"UPDATE Students SET {set_clause} WHERE student_id = %s"
        
        try:
            cursor.execute(query, tuple(values))
            # Check if any row was actually updated
            return cursor.rowcount > 0
        except mysql.connector.Error as err:
            print(f"Error updating student: {err}")
            return False

def delete_student(student_id: int):
    """Deletes a student from the database by their ID."""
    logger.info(f"Deleting student with ID: {student_id}")
    with get_db_cursor(commit=True) as cursor:
        if cursor is None: return False
        try:
            cursor.execute("DELETE FROM Students WHERE student_id = %s", (student_id,))
            # Check if a row was deleted
            return cursor.rowcount > 0
        except mysql.connector.Error as err:
            print(f"Error deleting student: {err}")
            return False


# ==============================================================================
# ADMIN TABLE FUNCTIONS
# ==============================================================================

def add_admin(full_name, email, password_hash, role='warden'):
    """
    Inserts a new admin record into the Admins table.
    Note: The password should be hashed *before* calling this function.
    """
    logger.info(f"Attempting to add admin: {full_name} ({email})")
    with get_db_cursor(commit=True) as cursor:
        if cursor is None: return "Database connection failed."
        try:
            query = """
            INSERT INTO Admins (full_name, email_address, password_hash, role)
            VALUES (%s, %s, %s, %s)
            """
            cursor.execute(query, (full_name, email, password_hash, role))
            print(f"Successfully added admin: {full_name}")
            return "Admin added successfully."
        except mysql.connector.Error as err:
            print(f"Error adding admin: {err}")
            # logger.error(f"Failed to add admin {email}: {err}")
            return f"Error: {err}"

def get_admin_by_email(email):
    """Fetches a single admin's details by their email address."""
    logger.info(f"Fetching admin with email: {email}")
    with get_db_cursor() as cursor:
        if cursor is None: return None
        try:
            cursor.execute("SELECT * FROM Admins WHERE email_address = %s", (email,))
            admin = cursor.fetchone()
            return admin
        except mysql.connector.Error as err:
            print(f"Error fetching admin: {err}")
            return None

# ==============================================================================
# ROOM MANAGEMENT FUNCTIONS (WITH COT LAYOUT)
# ==============================================================================

def add_room(room_data: dict, cots: list, facilities: list):
    """
    Adds a new room, its cots with specific positions, and its facilities.
    This is a transactional operation.
    """
    logger.info(f"Attempting to add room: {room_data.get('room_number')}")
    room_id = str(uuid.uuid4())
    with get_db_cursor(commit=True) as cursor:
        if cursor is None: return None
        try:
            # 1. Insert the room with its layout dimensions
            room_query = """
            INSERT INTO Rooms (room_id, room_number, floor, room_type, total_cots, price_per_year, 
                               advance_amount, gender_preference, room_dimensions, description,
                               layout_rows, layout_cols)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(room_query, (
                room_id, room_data['room_number'], room_data['floor'], room_data['room_type'],
                len(cots), room_data['price_per_year'], room_data.get('advance_amount'),
                room_data['gender_preference'], room_data.get('room_dimensions'), room_data.get('description'),
                room_data['layout_rows'], room_data['layout_cols']
            ))

            # 2. Insert the cots with their specific positions
            cots_to_insert = []
            for cot in cots:
                cots_to_insert.append((str(uuid.uuid4()), room_id, cot['cot_number'], cot['pos_x'], cot['pos_y']))
            
            cots_query = "INSERT INTO Cots (cot_id, room_id, cot_number, pos_x, pos_y) VALUES (%s, %s, %s, %s, %s)"
            cursor.executemany(cots_query, cots_to_insert)

            # 3. Insert the facilities for this room
            if facilities:
                facilities_to_insert = [(room_id, facility_id) for facility_id in facilities]
                facilities_query = "INSERT INTO RoomFacilities (room_id, facility_id) VALUES (%s, %s)"
                cursor.executemany(facilities_query, facilities_to_insert)

            return room_id
        except mysql.connector.Error as err:
            print(f"Error adding room: {err}")
            # The context manager will handle rollback on error if commit=False.
            # For true atomicity, you might need explicit transaction control.
            return None

def get_all_rooms():
    """Fetches all rooms, their facilities, and their cots with positions."""
    logger.info("Fetching all rooms.")
    with get_db_cursor() as cursor:
        if cursor is None: return []
        # This advanced query joins rooms with their facilities and cots,
        # aggregating the nested data into JSON arrays for efficient retrieval.
        query = """
        SELECT 
            r.*, 
            (SELECT IF(COUNT(f.facility_id) > 0, JSON_ARRAYAGG(JSON_OBJECT('facility_id', f.facility_id, 'facility_name', f.facility_name)), JSON_ARRAY())
             FROM RoomFacilities rf
             JOIN Facilities f ON rf.facility_id = f.facility_id
             WHERE rf.room_id = r.room_id) as facilities,
            (SELECT IF(COUNT(c.cot_id) > 0, JSON_ARRAYAGG(JSON_OBJECT('cot_id', c.cot_id, 'cot_number', c.cot_number, 'status', c.status, 'pos_x', c.pos_x, 'pos_y', c.pos_y)), JSON_ARRAY())
             FROM Cots c
             WHERE c.room_id = r.room_id) as cots
        FROM Rooms r
        """
        cursor.execute(query)
        rooms = cursor.fetchall()
        return rooms

def get_room_by_id(room_id: str):
    """Fetches a single room by its ID, including facilities and cots."""
    logger.info(f"Fetching room with ID: {room_id}")
    with get_db_cursor() as cursor:
        if cursor is None: return None
        query = """
        SELECT 
            r.*, 
            (SELECT IF(COUNT(f.facility_id) > 0, JSON_ARRAYAGG(JSON_OBJECT('facility_id', f.facility_id, 'facility_name', f.facility_name)), JSON_ARRAY())
             FROM RoomFacilities rf
             JOIN Facilities f ON rf.facility_id = f.facility_id
             WHERE rf.room_id = r.room_id) as facilities,
            (SELECT IF(COUNT(c.cot_id) > 0, JSON_ARRAYAGG(JSON_OBJECT('cot_id', c.cot_id, 'cot_number', c.cot_number, 'status', c.status, 'pos_x', c.pos_x, 'pos_y', c.pos_y)), JSON_ARRAY())
             FROM Cots c
             WHERE c.room_id = r.room_id) as cots
        FROM Rooms r
        WHERE r.room_id = %s
        """
        cursor.execute(query, (room_id,))
        room = cursor.fetchone()
        return room

def get_all_facilities():
    """Fetches all available facilities from the lookup table."""
    logger.info("Fetching all facilities.")
    with get_db_cursor() as cursor:
        if cursor is None: return []
        cursor.execute("SELECT * FROM Facilities")
        return cursor.fetchall()

def update_room(room_id: str, room_data: dict):
    """
    Updates a room's details, its associated facilities, and its cot layout.
    This is a transactional operation.
    """
    logger.info(f"Attempting to update room with ID: {room_id}")
    
    # Separate the complex lists from the simple room data
    cots = room_data.pop('cots', None)
    facilities = room_data.pop('facilities', None)
    
    # If a new cot layout is provided, we must also update total_cots
    if cots is not None:
        room_data['total_cots'] = len(cots)
    
    with get_db_cursor(commit=True) as cursor:
        if cursor is None: return False
        try:
            # 1. Update the main Rooms table if there is data for it
            if room_data:
                set_clause = ", ".join([f"{key} = %s" for key in room_data.keys()])
                values = list(room_data.values()) + [room_id]
                query = f"UPDATE Rooms SET {set_clause} WHERE room_id = %s"
                cursor.execute(query, tuple(values))

            # 2. If a new list of cots is provided, replace the old layout
            if cots is not None:
                # First, delete all existing cots for this room.
                # The DB will throw an error and stop this if any cot is booked (due to ON DELETE RESTRICT).
                delete_cots_query = "DELETE FROM Cots WHERE room_id = %s"
                cursor.execute(delete_cots_query, (room_id,))

                # Then, insert the new ones if the list is not empty
                if cots:
                    cots_to_insert = [(str(uuid.uuid4()), room_id, cot['cot_number'], cot['pos_x'], cot['pos_y']) for cot in cots]
                    insert_cots_query = "INSERT INTO Cots (cot_id, room_id, cot_number, pos_x, pos_y) VALUES (%s, %s, %s, %s, %s)"
                    cursor.executemany(insert_cots_query, cots_to_insert)

            # 3. If a new list of facilities is provided, update the junction table
            if facilities is not None:
                delete_facilities_query = "DELETE FROM RoomFacilities WHERE room_id = %s"
                cursor.execute(delete_facilities_query, (room_id,))
                if facilities:
                    facilities_to_insert = [(room_id, facility_id) for facility_id in facilities]
                    insert_facilities_query = "INSERT INTO RoomFacilities (room_id, facility_id) VALUES (%s, %s)"
                    cursor.executemany(insert_facilities_query, facilities_to_insert)
            
            logger.info(f"Successfully updated room ID: {room_id}")
            return True # Return True on success
        except mysql.connector.Error as err:
            # Catch foreign key constraint errors (IntegrityError) specifically
            if err.errno == 1451: # Foreign Key Constraint Fails code
                logger.error(f"Failed to update room {room_id}: Cannot delete a cot that is currently booked.")
                # Raise a specific exception to be caught by the API endpoint
                raise ValueError("Cannot update room layout because one or more cots are currently booked.")
            else:
                logger.error(f"Error updating room {room_id}: {err}")
                return False


def delete_room(room_id: str):
    """
    Deletes a room from the database.
    This will fail if any cot in the room is part of an active booking.
    """
    logger.info(f"Attempting to delete room with ID: {room_id}")
    with get_db_cursor(commit=True) as cursor:
        if cursor is None: return False
        try:
            query = "DELETE FROM Rooms WHERE room_id = %s"
            cursor.execute(query, (room_id,))
            
            # If rowcount is 0, it means the room was not found
            if cursor.rowcount == 0:
                return False
            
            logger.info(f"Successfully deleted room ID: {room_id}")
            return True
        except mysql.connector.Error as err:
            if err.errno == 1451: # Foreign Key Constraint Fails code
                logger.error(f"Failed to delete room {room_id}: One or more cots are booked.")
                raise ValueError("Cannot delete this room because one or more of its cots are part of an active booking.")
            else:
                logger.error(f"Error deleting room {room_id}: {err}")
                return False

# ==============================================================================
# BOOKING & PAYMENT MANAGEMENT FUNCTIONS
# ==============================================================================

def get_cot_details(cot_id: str):
    """Fetches details for a specific cot and its parent room."""
    logger.info(f"Fetching details for cot ID: {cot_id}")
    with get_db_cursor() as cursor:
        if cursor is None: return None
        query = "SELECT c.cot_id, c.status as cot_status, r.price_per_year FROM Cots c JOIN Rooms r ON c.room_id = r.room_id WHERE c.cot_id = %s"
        cursor.execute(query, (cot_id,))
        return cursor.fetchone()

# FILE: db_helper.py

def create_booking(booking_data: dict, payment_data: dict):
    """
    Creates a booking and its initial payment in a single transaction.
    Now correctly sets the initial payment status based on the payment method.
    """
    logger.info(f"Attempting to create booking for student ID: {booking_data.get('student_id')} and cot ID: {booking_data.get('cot_id')}")
    booking_id = str(uuid.uuid4())
    payment_id = str(uuid.uuid4())
    receipt_number = f"RCPT-{int(datetime.now().timestamp())}"
    
    # Determine the initial payment status
    initial_payment_status = 'Successful'
    if payment_data['payment_method'] == 'Online Payment':
        initial_payment_status = 'Pending'

    with get_db_cursor(commit=True) as cursor:
        if cursor is None: return None
        try:
            # 1. Create the new booking
            booking_query = "INSERT INTO Bookings (booking_id, student_id, cot_id, academic_year, check_in_date, emergency_contact_name, emergency_contact_mobile, total_amount_paid, pending_balance) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)"
            cursor.execute(booking_query, (
                booking_id, booking_data['student_id'], booking_data['cot_id'], 
                booking_data['academic_year'], booking_data['check_in_date'], 
                booking_data['emergency_contact_name'], booking_data['emergency_contact_mobile'], 
                booking_data['total_amount_paid'], booking_data['pending_balance']
            ))
            
            # 2. Create the initial payment record with the correct status
            payment_query = "INSERT INTO Payments (payment_id, booking_id, receipt_number, amount, payment_type, payment_method, received_date, notes, status) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)"
            cursor.execute(payment_query, (
                payment_id, booking_id, receipt_number, payment_data['amount'], 
                payment_data['payment_type'], payment_data['payment_method'], 
                datetime.now(), payment_data.get('notes'),
                initial_payment_status # Use the correctly determined status
            ))
            
            # 3. Update the cot's status to 'Occupied' to reserve it
            update_cot_query = "UPDATE Cots SET status = 'Occupied' WHERE cot_id = %s"
            cursor.execute(update_cot_query, (booking_data['cot_id'],))
            
            logger.info(f"Successfully created booking with ID: {booking_id} and initial payment status: {initial_payment_status}")
            return booking_id
        except mysql.connector.Error as err:
            logger.error(f"Error creating booking: {err}")
            return None


def update_booking_after_successful_payment(booking_id: str, payment_amount: float, payu_txnid: str):
    """
    Updates the booking balance and creates a new payment record after a successful PayU transaction.
    It now intelligently sets the payment_type based on the remaining balance.
    """
    logger.info(f"Updating booking and creating payment record for booking_id: {booking_id}")
    with get_db_cursor(commit=True) as cursor:
        if cursor is None: return False
        try:
            # 1. Update the booking's balance
            update_booking_query = "UPDATE Bookings SET total_amount_paid = total_amount_paid + %s, pending_balance = pending_balance - %s WHERE booking_id = %s"
            cursor.execute(update_booking_query, (payment_amount, payment_amount, booking_id))

            # 2. Check the new pending balance to determine the payment type
            get_balance_query = "SELECT pending_balance FROM Bookings WHERE booking_id = %s"
            cursor.execute(get_balance_query, (booking_id,))
            result = cursor.fetchone()
            new_pending_balance = result['pending_balance'] if result else 0

            payment_type = 'Partial Payment'
            if new_pending_balance <= 0:
                payment_type = 'Full Payment'

            # 3. Create a NEW, successful payment record for this transaction with the correct type
            payment_id = str(uuid.uuid4())
            payment_query = """
            INSERT INTO Payments 
                (payment_id, booking_id, receipt_number, amount, payment_type, 
                 payment_method, received_date, notes, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(payment_query, (
                payment_id, booking_id, payu_txnid, payment_amount,
                payment_type, # Use the dynamically determined payment type
                'Online Payment', datetime.now(),
                f'Paid via PayU. Transaction ID: {payu_txnid}', 'Successful'
            ))

            return True
        except mysql.connector.Error as err:
            logger.error(f"Error updating booking after payment: {err}")
            return False
        

def get_all_bookings():
    """Retrieves all bookings with limited nested details for performance."""
    logger.info("Fetching all bookings.")
    with get_db_cursor() as cursor:
        if cursor is None: return []
        query = """
        SELECT
            b.booking_id, b.academic_year, b.status, b.check_in_date,
            s.student_id, s.full_name, s.Registration_number,
            r.room_number, c.cot_number
        FROM Bookings b
        JOIN Students s ON b.student_id = s.student_id
        JOIN Cots c ON b.cot_id = c.cot_id
        JOIN Rooms r ON c.room_id = r.room_id
        ORDER BY b.created_at DESC
        """
        cursor.execute(query)
        return cursor.fetchall()

def get_booking_by_id(booking_id: str):
    """Retrieves a single detailed booking, updated for the new schema."""
    with get_db_cursor() as cursor:
        if cursor is None: return None
        # Updated query to remove check_out_date
        query = """
        SELECT
            b.*,
            s.student_id, s.full_name, s.email_address, s.mobile_number, s.Registration_number, s.Branch, s.Year, s.gender,
            r.room_id, r.room_number, r.floor, r.room_type, r.price_per_year, r.advance_amount, r.gender_preference, r.layout_rows, r.layout_cols, r.total_cots,
            COALESCE((SELECT JSON_ARRAYAGG(JSON_OBJECT('cot_id', c_inner.cot_id, 'cot_number', c_inner.cot_number, 'status', c_inner.status, 'pos_x', c_inner.pos_x, 'pos_y', c_inner.pos_y)) FROM Cots c_inner WHERE c_inner.room_id = r.room_id), JSON_ARRAY()) as cots,
            COALESCE((SELECT JSON_ARRAYAGG(JSON_OBJECT('facility_id', f.facility_id, 'facility_name', f.facility_name)) FROM RoomFacilities rf JOIN Facilities f ON rf.facility_id = f.facility_id WHERE rf.room_id = r.room_id), JSON_ARRAY()) as facilities,
            COALESCE((SELECT JSON_ARRAYAGG(JSON_OBJECT('payment_id', p.payment_id, 'booking_id', p.booking_id, 'receipt_number', p.receipt_number, 'amount', p.amount, 'payment_type', p.payment_type, 'payment_method', p.payment_method, 'received_date', p.received_date, 'status', p.status, 'notes', p.notes)) FROM Payments p WHERE p.booking_id = b.booking_id), JSON_ARRAY()) as payments
        FROM Bookings b
        JOIN Students s ON b.student_id = s.student_id
        JOIN Cots c ON b.cot_id = c.cot_id
        JOIN Rooms r ON c.room_id = r.room_id
        WHERE b.booking_id = %s
        """
        cursor.execute(query, (booking_id,))
        return cursor.fetchone()

def get_bookings_by_student_id(student_id: int):
    """Retrieves all bookings for a specific student, updated for the new schema."""
    with get_db_cursor() as cursor:
        if cursor is None: return []
        # Updated query to remove check_out_date
        query = """
        SELECT
            b.*,
            s.student_id, s.full_name, s.email_address, s.mobile_number, s.Registration_number, s.Branch, s.Year, s.gender,
            r.room_id, r.room_number, r.floor, r.room_type, r.price_per_year, r.advance_amount, r.gender_preference, r.layout_rows, r.layout_cols, r.total_cots,
            COALESCE((SELECT JSON_ARRAYAGG(JSON_OBJECT('cot_id', c_inner.cot_id, 'cot_number', c_inner.cot_number, 'status', c_inner.status, 'pos_x', c_inner.pos_x, 'pos_y', c_inner.pos_y)) FROM Cots c_inner WHERE c_inner.room_id = r.room_id), JSON_ARRAY()) as cots,
            COALESCE((SELECT JSON_ARRAYAGG(JSON_OBJECT('facility_id', f.facility_id, 'facility_name', f.facility_name)) FROM RoomFacilities rf JOIN Facilities f ON rf.facility_id = f.facility_id WHERE rf.room_id = r.room_id), JSON_ARRAY()) as facilities,
            COALESCE((SELECT JSON_ARRAYAGG(JSON_OBJECT('payment_id', p.payment_id, 'booking_id', p.booking_id, 'receipt_number', p.receipt_number, 'amount', p.amount, 'payment_type', p.payment_type, 'payment_method', p.payment_method, 'received_date', p.received_date, 'status', p.status, 'notes', p.notes)) FROM Payments p WHERE p.booking_id = b.booking_id), JSON_ARRAY()) as payments
        FROM Bookings b
        JOIN Students s ON b.student_id = s.student_id
        JOIN Cots c ON b.cot_id = c.cot_id
        JOIN Rooms r ON c.room_id = r.room_id
        WHERE b.student_id = %s
        ORDER BY b.created_at DESC
        """
        cursor.execute(query, (student_id,))
        return cursor.fetchall()



def update_booking_status(booking_id: str, status: str):
    """Updates the status of a booking."""
    logger.info(f"Updating status for booking ID: {booking_id} to {status}")
    with get_db_cursor(commit=True) as cursor:
        if cursor is None: return False
        query = "UPDATE Bookings SET status = %s WHERE booking_id = %s"
        cursor.execute(query, (status, booking_id))
        return cursor.rowcount > 0

def add_payment(payment_data: dict):
    """Adds a new payment to an existing booking and updates the balance."""
    logger.info(f"Adding payment for booking ID: {payment_data.get('booking_id')}")
    payment_id = str(uuid.uuid4())
    receipt_number = f"RCPT-{int(datetime.now().timestamp())}"
    with get_db_cursor(commit=True) as cursor:
        if cursor is None: return None, None
        try:
            # 1. Add the new payment
            payment_query = "INSERT INTO Payments (payment_id, booking_id, receipt_number, amount, payment_type, payment_method, received_date, notes) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)"
            cursor.execute(payment_query, (payment_id, payment_data['booking_id'], receipt_number, payment_data['amount'], payment_data['payment_type'], payment_data['payment_method'], datetime.now(), payment_data.get('notes')))
            
            # 2. Update the booking's balance
            update_booking_query = "UPDATE Bookings SET total_amount_paid = total_amount_paid + %s, pending_balance = pending_balance - %s WHERE booking_id = %s"
            cursor.execute(update_booking_query, (payment_data['amount'], payment_data['amount'], payment_data['booking_id']))
            
            # 3. Fetch the created payment to return it
            get_payment_query = "SELECT * FROM Payments WHERE payment_id = %s"
            cursor.execute(get_payment_query, (payment_id,))
            new_payment = cursor.fetchone()
            
            return new_payment
        except mysql.connector.Error as err:
            print(f"Error adding payment: {err}")
            return None
        

# Add this function to db_helper.py
def get_all_payu_transactions(skip: int = 0, limit: int = 100):
    """Gets all PayU transactions with pagination (Admin only)."""
    logger.info(f"Fetching all PayU transactions (limit: {limit}, offset: {skip})")
    with get_db_cursor() as cursor:
        if cursor is None: 
            return []
        try:
            query = """
            SELECT pt.*, b.booking_id, s.full_name, s.email_address
            FROM PayU_Transactions pt
            LEFT JOIN Bookings b ON pt.booking_id = b.booking_id
            LEFT JOIN Students s ON pt.student_id = s.student_id
            ORDER BY pt.created_at DESC
            LIMIT %s OFFSET %s
            """
            cursor.execute(query, (limit, skip))
            results = cursor.fetchall()
            
            # Parse JSON gateway_response for each result
            for result in results:
                if result.get('gateway_response'):
                    try:
                        result['gateway_response'] = json.loads(result['gateway_response'])
                    except (json.JSONDecodeError, TypeError):
                        result['gateway_response'] = {}
                        
            return results
            
        except mysql.connector.Error as err:
            logger.error(f"Error fetching all PayU transactions: {err}")
            return []
    
def get_all_payments():
    """Retrieves all payments with associated student and room details."""
    logger.info("Fetching all payments.")
    with get_db_cursor() as cursor:
        if cursor is None: return []
        query = """
        SELECT
            p.*,
            s.full_name, s.Registration_number,
            r.room_number
        FROM Payments p
        JOIN Bookings b ON p.booking_id = b.booking_id
        JOIN Students s ON b.student_id = s.student_id
        JOIN Cots c ON b.cot_id = c.cot_id
        JOIN Rooms r ON c.room_id = r.room_id
        ORDER BY p.received_date DESC
        """
        cursor.execute(query)
        return cursor.fetchall()

def get_payments_by_student_id(student_id: int):
    """Retrieves all payments for a specific student."""
    logger.info(f"Fetching all payments for student ID: {student_id}")
    with get_db_cursor() as cursor:
        if cursor is None: return []
        query = """
        SELECT
            p.*,
            r.room_number
        FROM Payments p
        JOIN Bookings b ON p.booking_id = b.booking_id
        JOIN Cots c ON b.cot_id = c.cot_id
        JOIN Rooms r ON c.room_id = r.room_id
        WHERE b.student_id = %s
        ORDER BY p.received_date DESC
        """
        cursor.execute(query, (student_id,))
        return cursor.fetchall()


def get_student_dashboard_summary(student_id: int):
    """
    Calculates and retrieves a summary of a student's booking and payment history.
    """
    logger.info(f"Fetching dashboard summary for student ID: {student_id}")
    with get_db_cursor() as cursor:
        if cursor is None: return None
        try:
            query = """
            SELECT
                -- 1. Count the total number of bookings for this student
                (SELECT COUNT(*) FROM Bookings WHERE student_id = %s) AS total_bookings,
                
                -- 2. Count only the 'Successful' payments for this student
                (SELECT COUNT(*) FROM Payments p JOIN Bookings b ON p.booking_id = b.booking_id WHERE b.student_id = %s AND p.status = 'Successful') AS successful_payments,
                
                -- 3. Sum the pending balance from all bookings for this student
                (SELECT SUM(pending_balance) FROM Bookings WHERE student_id = %s) AS total_balance_due
            """
            # The student_id is passed three times to the query
            cursor.execute(query, (student_id, student_id, student_id))
            summary = cursor.fetchone()
            
            # Handle case where a student has no bookings yet
            if summary and summary['total_balance_due'] is None:
                summary['total_balance_due'] = 0.0
                
            return summary
        except mysql.connector.Error as err:
            logger.error(f"Error fetching student dashboard summary for ID {student_id}: {err}")
            return None


# ==============================================================================
# MAIN BLOCK FOR TESTING
# ==============================================================================

if __name__ == "__main__":
    # This block will only run when you execute db_helper.py directly.
    

    print("--- Running DB Helper Tests ---")

    
    # to securely hash passwords. We are using placeholder strings here for demonstration.
    sample_student_password_hash = "hashed_student_password_123"
    sample_admin_password_hash = "hashed_admin_password_456"

    # --- Test Student Functions ---
    print("\n--- Testing Student Functions ---")
    add_student(
        "Arjun Kumar", "arjun.kumar@example.com", "9876543210",
        "STU101", "CSE", "2", sample_student_password_hash
    )
    student = get_student_by_email("arjun.kumar@example.com")
    if student:
        print("Found student:", student)
    else:
        print("Could not find student.")

    all_students = get_all_students()
    print("All students found:", len(all_students))
    print(all_students)


    # --- Test Admin Functions ---
    print("\n--- Testing Admin Functions ---")
    add_admin("Priya Sharma", "priya.sharma@hostel.com", sample_admin_password_hash, "super_admin")
    admin = get_admin_by_email("priya.sharma@hostel.com")
    if admin:
        print("Found admin:", admin)
    else:
        print("Could not find admin.")

    print("\n--- DB Helper Tests Finished ---")
