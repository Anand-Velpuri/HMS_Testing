from fastapi import FastAPI, Depends, HTTPException, status, Response, Request
from fastapi.security import OAuth2PasswordRequestForm
from payu_service import payu_service
from fastapi.responses import HTMLResponse, RedirectResponse
import logging
from fastapi.middleware.cors import CORSMiddleware
from typing import List
import json
from logging_setup import setup_logger
# Import modules from our application
import db_helper
import schemas
import security
from config import settings

app = FastAPI(
    title="Hostel Management System API",
    description="A production-ready API for managing hostel operations.",
    version="1.0.0"
)

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
# logger = logging.getLogger('db_helper') # remove this if you don't want to log in terminal
logger = setup_logger('server') # this is for logging to a file

# --- CORS Middleware ---
# Allows your frontend to communicate with this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==============================================================================
# SECTION: AUTHENTICATION & REGISTRATION
# ==============================================================================

# @app.post("/login", response_model=schemas.Token)
# async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends()):
#     """
#     Provides a JWT token for valid users (students or admins).
#     """
#     user = None
#     user_type = None
    
#     # First, check if the user is a student
#     student = db_helper.get_student_by_email(form_data.username)
#     if student and security.verify_password(form_data.password, student['password_hash']):
#         user = student
#         user_type = "student"
    
#     # If not a student, check if they are an admin
#     if not user:
#         admin = db_helper.get_admin_by_email(form_data.username)
#         if admin and security.verify_password(form_data.password, admin['password_hash']):
#             user = admin
#             user_type = "admin"

#     # If no user was found, raise an error
#     if not user:
#         raise HTTPException(
#             status_code=status.HTTP_401_UNAUTHORIZED,
#             detail="Incorrect email or password",
#             headers={"WWW-Authenticate": "Bearer"},
#         )

#     # Create and return the JWT access token
#     access_token = security.create_access_token(
#         data={"sub": user['email_address'], "type": user_type}
#     )
    
#     return {"access_token": access_token, "token_type": "bearer"}

@app.post("/student/login", response_model=schemas.Token, tags=["Authentication"])
async def student_login(form_data: OAuth2PasswordRequestForm = Depends()):
    """Provides a JWT token for valid students."""
    student = db_helper.get_student_by_email(form_data.username)
    if not student or not security.verify_password(form_data.password, student['password_hash']):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token = security.create_access_token(
        data={"sub": student['email_address'], "type": "student"}
    )
    return {"access_token": access_token, "token_type": "bearer"}

@app.post("/admin/login", response_model=schemas.Token, tags=["Authentication"])
async def admin_login(form_data: OAuth2PasswordRequestForm = Depends()):
    """Provides a JWT token for valid admins."""
    admin = db_helper.get_admin_by_email(form_data.username)
    if not admin or not security.verify_password(form_data.password, admin['password_hash']):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = security.create_access_token(
        data={"sub": admin['email_address'], "type": "admin"}
    )
    return {"access_token": access_token, "token_type": "bearer"}

@app.post("/students/register", response_model=schemas.StudentResponse, status_code=status.HTTP_201_CREATED)
def register_student(student: schemas.StudentCreate):
    """
    CREATE (C): Registers a new student. This is a public endpoint.
    """
    db_student = db_helper.get_student_by_email(student.email_address)
    if db_student:
        raise HTTPException(status_code=400, detail="Email already registered")

    hashed_password = security.get_password_hash(student.password)
    db_helper.add_student(
        full_name=student.full_name, email=student.email_address, mobile=student.mobile_number,
        reg_no=student.Registration_number, branch=student.Branch, year=student.Year,
        password_hash=hashed_password, gender=student.gender
    )
    new_student = db_helper.get_student_by_email(student.email_address)
    return new_student

@app.get("/users/me")
def read_users_me(current_user: dict = Depends(security.get_current_user)):
    """
    Returns the details of the currently authenticated user (student or admin).
    """
    current_user.pop('password_hash', None)
    return current_user





# ==============================================================================
# SECTION: PAYU PAYMENT GATEWAY
# ==============================================================================
@app.post("/api/payments/initiate", tags=["Payments (PayU)"])
def initiate_payment(payment_request: schemas.PayUPaymentRequest, current_user: dict = Depends(security.get_current_user)):
    try:
        booking = db_helper.get_booking_by_id(payment_request.booking_id)
        if not booking: raise HTTPException(status_code=404, detail="Booking not found")
        
        if current_user.get("user_type") == "student" and booking['student_id'] != current_user['student_id']:
            raise HTTPException(status_code=403, detail="You can only pay for your own bookings")
        
        if payment_request.amount > booking['pending_balance']:
            raise HTTPException(status_code=400, detail=f"Payment amount exceeds pending balance of ₹{booking['pending_balance']}")
        
        student = db_helper.get_student_by_id(booking['student_id'])
        payment_data = payu_service.create_payment_request(
            amount=payment_request.amount,
            student_email=student['email_address'],
            student_name=student['full_name'],
            student_phone=student['mobile_number'],
            booking_id=payment_request.booking_id
        )
        
        transaction_data = {'booking_id': payment_request.booking_id, 'student_id': booking['student_id'], 'payu_txnid': payment_data['txnid'], 'amount': payment_request.amount}
        transaction_id = db_helper.create_payu_transaction(transaction_data)
        if not transaction_id: raise HTTPException(status_code=500, detail="Failed to create transaction record")
        
        return {"success": True, "payment_data": payment_data}
    except Exception as e:
        logger.error(f"Error initiating payment: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/payments/callback/success", include_in_schema=False)
async def payment_success_callback(request: Request):
    response_data = dict(await request.form())
    txnid = response_data.get("txnid")
    logger.info(f"PayU success callback received for txnid: {txnid}")
    verification_result = payu_service.verify_payment_response(response_data)
    update_data = {'status': 'success' if verification_result['status'] == 'success' else 'failure', 'payu_mihpayid': verification_result.get('payu_id'), 'gateway_response': verification_result['gateway_response'], 'hash_verified': verification_result['is_valid']}
    db_helper.update_payu_transaction(txnid, update_data)

    if verification_result['is_valid'] and verification_result['status'] == 'success':
        # Use the new, correct function to update the booking and payment records
        booking_updated = db_helper.update_booking_after_successful_payment(
            verification_result['booking_id'], 
            verification_result['amount'], 
            verification_result['transaction_id']
        )
        if booking_updated:
            return RedirectResponse(url=f"{settings.PAYU_SUCCESS_URL}?txnid={txnid}")
            
    return RedirectResponse(url=f"{settings.PAYU_FAILURE_URL}?txnid={txnid}&error=payment_failed_or_tampered")

@app.post("/api/payments/callback/failure", include_in_schema=False)
async def payment_failure_callback(request: Request):
    """Handles the failure callback from PayU by reading all form data."""
    response_data = dict(await request.form())
    txnid = response_data.get("txnid")
    logger.info(f"PayU failure callback received for txnid: {txnid}")
    update_data = {'status': 'failure', 'gateway_response': response_data}
    db_helper.update_payu_transaction(txnid, update_data)
    
    return RedirectResponse(url=f"{settings.PAYU_FAILURE_URL}?txnid={txnid}")

@app.get("/api/payments/transaction/{txnid}", response_model=schemas.PayUTransactionResponse, tags=["Payments (PayU)"])
def get_transaction_details(txnid: str, current_user: dict = Depends(security.get_current_user)):
    """
    Get PayU transaction details by transaction ID (Students and Admins).
    """
    transaction = db_helper.get_payu_transaction_by_txnid(txnid)
    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")
    
    # Security Check: Admins can view any transaction, but students can only view their own.
    if current_user.get("user_type") == "student":
        if transaction['student_id'] != current_user['student_id']:
            raise HTTPException(status_code=403, detail="You are not authorized to view this transaction.")
            
    return transaction
# ==============================================================================
# SECTION: STUDENT MANAGEMENT (ADMIN-ONLY)
# ==============================================================================

@app.get("/students/", response_model=List[schemas.StudentResponse])
def get_all_students(skip: int = 0, limit: int = 100, current_admin: dict = Depends(security.get_current_admin_user)):
    """
    READ ALL (R): Retrieves a list of all students.
    Accessible only by authenticated admins.
    """
    students = db_helper.get_all_students()
    return students

@app.get("/students/{student_id}", response_model=schemas.StudentResponse)
def get_student(student_id: int, current_admin: dict = Depends(security.get_current_admin_user)):
    """
    READ ONE (R): Retrieves a single student by their ID.
    Accessible only by authenticated admins.
    """
    db_student = db_helper.get_student_by_id(student_id)
    if db_student is None:
        raise HTTPException(status_code=404, detail="Student not found")
    return db_student

@app.put("/students/{student_id}", response_model=schemas.StudentResponse)
def update_student(student_id: int, student: schemas.StudentUpdate, current_admin: dict = Depends(security.get_current_admin_user)):
    """
    UPDATE (U): Updates a student's details.
    Accessible only by authenticated admins.
    """
    # Create a dictionary of the fields to update, excluding any that were not set
    update_data = student.model_dump(exclude_unset=True)
    
    if not update_data:
        raise HTTPException(status_code=400, detail="No update data provided")

    if not db_helper.update_student(student_id, update_data):
        raise HTTPException(status_code=404, detail="Student not found or update failed")
    
    # Return the updated student record
    return db_helper.get_student_by_id(student_id)

@app.delete("/students/{student_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_student(student_id: int, current_admin: dict = Depends(security.get_current_admin_user)):
    """
    DELETE (D): Deletes a student from the system.
    Accessible only by authenticated admins.
    """
    if not db_helper.delete_student(student_id):
        raise HTTPException(status_code=404, detail="Student not found")
    # Return a 204 response which has no content
    return Response(status_code=status.HTTP_204_NO_CONTENT)

# ==============================================================================
# SECTION: ADMIN MANAGEMENT (For Admins)
# ==============================================================================

@app.post("/admins/register", response_model=schemas.AdminResponse, status_code=status.HTTP_201_CREATED)
def register_admin(admin: schemas.AdminCreate, current_admin: dict = Depends(security.get_current_admin_user)):
    """
    Creates a new admin. Accessible only by other authenticated admins.
    """
    db_admin = db_helper.get_admin_by_email(admin.email_address)
    if db_admin:
        raise HTTPException(status_code=400, detail="Email already registered")

    hashed_password = security.get_password_hash(admin.password)
    db_helper.add_admin(
        full_name=admin.full_name, email=admin.email_address,
        password_hash=hashed_password, role=admin.role
    )
    new_admin = db_helper.get_admin_by_email(admin.email_address)
    return new_admin

# ==============================================================================
# ROOM MANAGEMENT ROUTES (WITH COT LAYOUT)
# ==============================================================================

@app.post("/rooms", response_model=schemas.RoomCreateResponse, status_code=status.HTTP_201_CREATED, tags=["Rooms"])
def create_room(room: schemas.RoomCreate, current_admin: dict = Depends(security.get_current_admin_user)):
    """
    Creates a new room, its cots with specific positions, and links its facilities.
    """
    # Extract the different parts of the data from the request body
    room_data = room.model_dump(exclude={'cots', 'facilities'})
    cots_list = [cot.model_dump() for cot in room.cots]
    facilities_list = room.facilities
    
    # Pass the separated data to the db_helper function
    room_id = db_helper.add_room(room_data, cots_list, facilities_list)
    if not room_id:
        raise HTTPException(status_code=500, detail="Failed to create room.")
    
    return {"message": "Room created successfully", "room_id": room_id}

@app.get("/rooms", response_model=List[schemas.RoomResponse], tags=["Rooms"])
def get_all_rooms(current_user: dict = Depends(security.get_current_user)):
    """
    Retrieves all rooms along with their facilities and cot layouts.
    """
    rooms_from_db = db_helper.get_all_rooms()
    
    # The DB returns facilities and cots as JSON strings, so we need to parse them.
    for room in rooms_from_db:
        if isinstance(room.get('facilities'), str):
            room['facilities'] = json.loads(room['facilities'])
        if isinstance(room.get('cots'), str):
            room['cots'] = json.loads(room['cots'])
            
    return rooms_from_db

@app.get("/rooms/{room_id}", response_model=schemas.RoomResponse, tags=["Rooms"])
def get_room(room_id: str, current_user: dict = Depends(security.get_current_user)):
    """
    Retrieves a single room by its ID, including its layout.
    (Accessible by both Admins and Students)
    """
    room = db_helper.get_room_by_id(room_id)
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")
    
    # Parse the JSON string fields from the database
    if isinstance(room.get('facilities'), str):
        room['facilities'] = json.loads(room['facilities'])
    if isinstance(room.get('cots'), str):
        room['cots'] = json.loads(room['cots'])
        
    return room

@app.get("/facilities", response_model=List[schemas.Facility], tags=["Rooms"])
def get_all_facilities(current_user: dict = Depends(security.get_current_user)):
    """
    Retrieves all available facilities that can be assigned to a room.
    """
    return db_helper.get_all_facilities()


@app.put("/rooms/{room_id}", response_model=schemas.RoomResponse, tags=["Rooms"])
def update_room(room_id: str, room_update: schemas.RoomUpdate, current_admin: dict = Depends(security.get_current_admin_user)):
    """
    (Admin Only) Updates a room's details, including its full cot layout and facilities.
    """
    update_data = room_update.model_dump(exclude_unset=True)
    
    if not update_data:
        raise HTTPException(status_code=400, detail="No update data provided.")

    # Check if the room exists first
    if not db_helper.get_room_by_id(room_id):
        raise HTTPException(status_code=404, detail="Room not found.")

    try:
        if not db_helper.update_room(room_id, update_data):
            raise HTTPException(status_code=500, detail="Failed to update room due to a database error.")
    except ValueError as e:
        # Catch the specific error raised by db_helper for booked cots
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
    
    # Fetch and return the full, updated room details
    updated_room = db_helper.get_room_by_id(room_id)
    if isinstance(updated_room.get('facilities'), str): updated_room['facilities'] = json.loads(updated_room['facilities'])
    if isinstance(updated_room.get('cots'), str): updated_room['cots'] = json.loads(updated_room['cots'])
        
    return updated_room

@app.delete("/rooms/{room_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Rooms"])
def delete_room(room_id: str, current_admin: dict = Depends(security.get_current_admin_user)):
    """
    (Admin Only) Deletes a room and its associated cots and facilities.
    This will fail if any cot in the room is currently booked.
    """
    try:
        if not db_helper.delete_room(room_id):
            # This handles the case where the room_id doesn't exist
            raise HTTPException(status_code=404, detail="Room not found.")
    except ValueError as e:
        # This catches the specific error for booked cots from db_helper
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
    
    return Response(status_code=status.HTTP_204_NO_CONTENT)

# ==============================================================================
# ROOM MANAGEMENT ROUTES
# ==============================================================================
# @app.post("/api/rooms", response_model=schemas.RoomCreateResponse, status_code=status.HTTP_201_CREATED, tags=["Rooms"])
# def create_room(room: schemas.RoomCreate, current_admin: dict = Depends(security.get_current_admin_user)):
#     room_data = room.model_dump(exclude={'cots', 'facilities'})
#     cots_list = [cot.model_dump() for cot in room.cots]
#     facilities_list = room.facilities
#     room_id = db_helper.add_room(room_data, cots_list, facilities_list)
#     if not room_id:
#         raise HTTPException(status_code=500, detail="Failed to create room.")
#     return {"message": "Room created successfully", "room_id": room_id}
# @app.get("/api/rooms", response_model=List[schemas.RoomResponse], tags=["Rooms"])
# def get_all_rooms(current_user: dict = Depends(security.get_current_user)):
#     rooms_from_db = db_helper.get_all_rooms()
#     for room in rooms_from_db:
#         if isinstance(room.get('facilities'), str):
#             room['facilities'] = json.loads(room['facilities'])
#         if isinstance(room.get('cots'), str):
#             room['cots'] = json.loads(room['cots'])
#     return rooms_from_db
# @app.get("/api/rooms/{room_id}", response_model=schemas.RoomResponse, tags=["Rooms"])
# def get_room(room_id: str, current_user: dict = Depends(security.get_current_user)):
#     room = db_helper.get_room_by_id(room_id)
#     if not room:
#         raise HTTPException(status_code=404, detail="Room not found")
#     if isinstance(room.get('facilities'), str):
#         room['facilities'] = json.loads(room['facilities'])
#     if isinstance(room.get('cots'), str):
#         room['cots'] = json.loads(room['cots'])
#     return room
# @app.get("/api/facilities", response_model=List[schemas.Facility], tags=["Rooms"])
# def get_all_facilities(current_user: dict = Depends(security.get_current_user)):
#     return db_helper.get_all_facilities()

# ==============================================================================
# BOOKING & PAYMENT MANAGEMENT ROUTES
# ==============================================================================

# --- STUDENT-SPECIFIC BOOKING ENDPOINTS ---

@app.post("/bookings/me", tags=["Bookings (Student)"], status_code=status.HTTP_201_CREATED)
def create_own_booking(booking: schemas.StudentBookingCreate, current_student: dict = Depends(security.get_current_user)):
    """Creates a new booking for the currently logged-in student."""
    if current_student.get("user_type") != "student":
        raise HTTPException(status_code=403, detail="Only students can create their own bookings.")
    student_id = current_student['student_id']
    cot_details = db_helper.get_cot_details(booking.cot_id)
    if not cot_details: raise HTTPException(status_code=404, detail=f"Cot with ID {booking.cot_id} not found.")
    if cot_details['cot_status'] == 'Occupied': raise HTTPException(status_code=400, detail=f"Cot {booking.cot_id} is already occupied.")
    
    total_price = cot_details['price_per_year']
    booking_data_for_db = booking.model_dump(exclude={'payment_amount', 'payment_method', 'payment_type', 'notes'})
    booking_data_for_db['student_id'] = student_id
    
    if booking.payment_method == 'Online Payment':
        booking_data_for_db['total_amount_paid'] = 0.00
        booking_data_for_db['pending_balance'] = total_price
    else:
        booking_data_for_db['total_amount_paid'] = booking.payment_amount
        booking_data_for_db['pending_balance'] = float(total_price) - booking.payment_amount

    payment_data_for_db = {"amount": booking.payment_amount, "payment_method": booking.payment_method, "payment_type": booking.payment_type, "notes": booking.notes}
    booking_id = db_helper.create_booking(booking_data_for_db, payment_data_for_db)
    if not booking_id: raise HTTPException(status_code=500, detail="Failed to create booking.")
    return {"message": "Booking created successfully", "booking_id": booking_id}

@app.get("/bookings/me", response_model=List[schemas.BookingResponse], tags=["Bookings (Student)"])
def get_my_bookings(current_student: dict = Depends(security.get_current_user)):
    """Retrieves all bookings for the currently logged-in student."""
    if current_student.get("user_type") != "student":
        raise HTTPException(status_code=403, detail="This endpoint is for students only.")
    
    bookings = db_helper.get_bookings_by_student_id(current_student['student_id'])
    for booking in bookings:
        # Calculate total_payment_status based on pending_balance
        if booking['pending_balance'] <= 0:
            booking['total_payment_status'] = "Completed"
        else:
            booking['total_payment_status'] = "Incomplete"
            
        # Process nested JSON data
        booking['student'] = {k: v for k, v in booking.items() if k in schemas.StudentResponse.model_fields}
        booking['room'] = {k: v for k, v in booking.items() if k in schemas.RoomResponse.model_fields}
        if isinstance(booking.get('payments'), str): booking['payments'] = json.loads(booking['payments'])
        if isinstance(booking.get('facilities'), str): booking['room']['facilities'] = json.loads(booking['facilities'])
        if isinstance(booking.get('cots'), str): booking['room']['cots'] = json.loads(booking['cots'])
    return bookings

@app.get("/bookings/me", response_model=List[schemas.BookingResponse], tags=["Bookings (Student)"])
def get_my_bookings(current_student: dict = Depends(security.get_current_user)):
    """Retrieves all bookings for the currently logged-in student."""
    if current_student.get("user_type") != "student":
        raise HTTPException(status_code=403, detail="This endpoint is for students only.")
    
    bookings = db_helper.get_bookings_by_student_id(current_student['student_id'])
    for booking in bookings:
        # Process nested JSON data
        booking['student'] = {k: v for k, v in booking.items() if k in schemas.StudentResponse.model_fields}
        booking['room'] = {k: v for k, v in booking.items() if k in schemas.RoomResponse.model_fields}
        if isinstance(booking.get('payments'), str): booking['payments'] = json.loads(booking['payments'])
        if isinstance(booking.get('facilities'), str): booking['room']['facilities'] = json.loads(booking['facilities'])
        if isinstance(booking.get('cots'), str): booking['room']['cots'] = json.loads(booking['cots'])
    return bookings

@app.get("/payments/me", response_model=List[schemas.StudentPaymentHistoryResponse], tags=["Payments (Student)"])
def get_my_payment_history(current_student: dict = Depends(security.get_current_user)):
    """Retrieves the payment history for the currently logged-in student."""
    if current_student.get("user_type") != "student":
        raise HTTPException(status_code=403, detail="This endpoint is for students only.")
    return db_helper.get_payments_by_student_id(current_student['student_id'])

@app.get("/students/dashboard/me", response_model=schemas.StudentDashboardSummary, tags=["Students"])
def get_my_dashboard_summary(current_student: dict = Depends(security.get_current_user)):
    """
    Retrieves a dashboard summary for the currently logged-in student.
    """
    if current_student.get("user_type") != "student":
        raise HTTPException(status_code=403, detail="This endpoint is for students only.")
    
    summary = db_helper.get_student_dashboard_summary(current_student['student_id'])
    
    if summary is None:
        raise HTTPException(status_code=500, detail="Could not fetch dashboard summary.")
        
    return summary

# --- ADMIN-SPECIFIC BOOKING & PAYMENT ENDPOINTS ---

@app.post("/admin/bookings", tags=["Bookings (Admin)"], status_code=status.HTTP_201_CREATED)
def create_booking_for_student(booking: schemas.AdminBookingCreate, current_admin: dict = Depends(security.get_current_admin_user)):
    if not db_helper.get_student_by_id(booking.student_id):
        raise HTTPException(status_code=404, detail=f"Student with ID {booking.student_id} not found.")
    cot_details = db_helper.get_cot_details(booking.cot_id)
    if not cot_details: raise HTTPException(status_code=404, detail=f"Cot with ID {booking.cot_id} not found.")
    if cot_details['cot_status'] == 'Occupied': raise HTTPException(status_code=400, detail=f"Cot {booking.cot_id} is already occupied.")
    
    total_price = cot_details['price_per_year']
    booking_data_for_db = booking.model_dump(exclude={'payment_amount', 'payment_method', 'payment_type', 'notes'})
    
    if booking.payment_method == 'Online Payment':
        booking_data_for_db['total_amount_paid'] = 0.00
        booking_data_for_db['pending_balance'] = total_price
    else: # For Cash, Cheque, etc.
        booking_data_for_db['total_amount_paid'] = booking.payment_amount
        booking_data_for_db['pending_balance'] = float(total_price) - booking.payment_amount

    payment_data_for_db = {"amount": booking.payment_amount, "payment_method": booking.payment_method, "payment_type": booking.payment_type, "notes": booking.notes}
    booking_id = db_helper.create_booking(booking_data_for_db, payment_data_for_db)
    if not booking_id: raise HTTPException(status_code=500, detail="Failed to create booking.")
    return {"message": "Booking created successfully", "booking_id": booking_id}

@app.get("/admin/bookings", tags=["Bookings (Admin)"])
def get_all_bookings(current_admin: dict = Depends(security.get_current_admin_user)):
    """(Admin) Retrieves a list of all bookings in the system."""
    return db_helper.get_all_bookings()

@app.get("/admin/bookings/{booking_id}", response_model=schemas.BookingResponse, tags=["Bookings (Admin)"])
def get_booking(booking_id: str, current_admin: dict = Depends(security.get_current_admin_user)):
    """(Admin) Retrieves a single, detailed booking by its ID."""
    booking = db_helper.get_booking_by_id(booking_id)
    if not booking: raise HTTPException(status_code=404, detail="Booking not found.")
    
    # Calculate total_payment_status based on pending_balance
    if booking['pending_balance'] <= 0:
        booking['total_payment_status'] = "Completed"
    else:
        booking['total_payment_status'] = "Incomplete"
        
    # Process nested JSON data
    booking['student'] = {k: v for k, v in booking.items() if k in schemas.StudentResponse.model_fields}
    booking['room'] = {k: v for k, v in booking.items() if k in schemas.RoomResponse.model_fields}
    if isinstance(booking.get('payments'), str): booking['payments'] = json.loads(booking['payments'])
    if isinstance(booking.get('facilities'), str): booking['room']['facilities'] = json.loads(booking['facilities'])
    if isinstance(booking.get('cots'), str): booking['room']['cots'] = json.loads(booking['cots'])
    return booking

@app.put("/admin/bookings/{booking_id}/status", tags=["Bookings (Admin)"])
def update_booking_status(booking_id: str, status_update: schemas.BookingStatusUpdate, current_admin: dict = Depends(security.get_current_admin_user)):
    """(Admin) Updates a booking's status (e.g., 'Active', 'Completed', 'Cancelled')."""
    if not db_helper.update_booking_status(booking_id, status_update.status):
        raise HTTPException(status_code=404, detail="Booking not found or update failed.")
    return {"message": f"Booking status updated to {status_update.status}"}

@app.post("/admin/payments", tags=["Payments (Admin)"], response_model=schemas.PaymentResponse)
def add_new_payment(payment: schemas.PaymentCreate, current_admin: dict = Depends(security.get_current_admin_user)):
    """(Admin) Records a new payment for an existing booking."""
    new_payment = db_helper.add_payment(payment.model_dump())
    if not new_payment:
        raise HTTPException(status_code=500, detail="Failed to add payment. Check if booking_id is valid.")
    return new_payment

@app.get("/admin/payments", response_model=List[schemas.AdminPaymentHistoryResponse], tags=["Payments (Admin)"])
def get_all_payments(current_admin: dict = Depends(security.get_current_admin_user)):
    """(Admin) Retrieves a list of all payments in the system."""
    return db_helper.get_all_payments()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)