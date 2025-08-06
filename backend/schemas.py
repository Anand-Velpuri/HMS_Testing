from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import date, datetime
from typing import Optional, Dict, Any
import json



# ==============================================================================
# PAYU PAYMENT GATEWAY SCHEMAS  
# ==============================================================================

class PayUPaymentRequest(BaseModel):
    booking_id: str
    amount: float = Field(..., gt=0)
    product_info: str = "Hostel Room Booking"

class PayUPaymentResponse(BaseModel):
    key: str
    txnid: str
    amount: str
    productinfo: str
    firstname: str
    email: str
    phone: str
    hash: str
    surl: str
    furl: str
    udf1: str  # booking_id
    action_url: str

class PayUCallbackData(BaseModel):
    # This model represents the data received from the PayU webhook
    mihpayid: Optional[str] = None
    status: str
    txnid: str
    amount: str
    productinfo: str
    firstname: str
    email: str
    udf1: Optional[str] = None  # booking_id
    hash: str

class PayUTransactionResponse(BaseModel):
    transaction_id: str
    booking_id: str
    payu_txnid: str
    payu_mihpayid: Optional[str] = None
    amount: float
    status: str
    hash_verified: bool
    gateway_response: Dict[str, Any] = {}
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True

class PaymentInitiateResponse(BaseModel):
    success: bool
    message: str
    payment_data: Optional[PayUPaymentResponse] = None
    transaction_id: Optional[str] = None

class PaymentCallbackResponse(BaseModel):
    success: bool
    message: str
    transaction_details: Optional[PayUTransactionResponse] = None
    booking_updated: bool = False

# --- Token Schemas ---
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    email: Optional[EmailStr] = None
    user_type: Optional[str] = None

# --- User Schemas ---

# Shared properties for a user
class UserBase(BaseModel):
    email_address: EmailStr
    full_name: str

# Properties to receive via API on creation
class UserCreate(UserBase):
    password: str

# --- Student Schemas ---
class StudentCreate(UserCreate):
    mobile_number: str
    Registration_number: str
    Branch: str
    Year: str
    gender: str

# Public-facing student data (omits password)
class StudentResponse(UserBase):
    student_id: int
    mobile_number: str
    Registration_number: str
    Branch: str
    Year: str
    gender: str
    
    class Config:
        from_attributes = True # for orm_mode in Pydantic v2

# Model for updating a student. All fields are optional.
class StudentUpdate(BaseModel):
    full_name: Optional[str] = None
    email_address: Optional[EmailStr] = None
    mobile_number: Optional[str] = None
    Registration_number: Optional[str] = None
    Branch: Optional[str] = None
    Year: Optional[str] = None
    gender: Optional[str] = None

# --- Admin Schemas ---
class AdminCreate(UserCreate):
    role: str = 'warden'

# Public-facing admin data (omits password)
class AdminResponse(UserBase):
    admin_id: int
    role: str

    class Config:
        from_attributes = True

# ==============================================================================
# ROOM MANAGEMENT SCHEMAS (WITH COT LAYOUT)
# ==============================================================================

class Facility(BaseModel):
    facility_id: str
    facility_name: str
    class Config: from_attributes = True

# NEW: Schema for a single cot's position and number
class CotCreate(BaseModel):
    cot_number: int
    pos_x: int
    pos_y: int

# NEW: Schema for a cot when returned by the API
class CotResponse(CotCreate):
    cot_id: str
    status: str
    class Config: from_attributes = True

class RoomCreateResponse(BaseModel):
    message: str
    room_id: str

# UPDATED: Room creation now includes layout and a list of cots
class RoomCreate(BaseModel):
    room_number: str
    floor: str # 'GROUND', 'FIRST', etc.
    room_type: str # 'Normal', 'Deluxe', 'Super Deluxe'
    price_per_year: float
    advance_amount: float = 5000.00
    gender_preference: str # 'Male', 'Female'
    room_dimensions: Optional[str] = None
    description: Optional[str] = None
    
    # Layout details
    layout_rows: int
    layout_cols: int
    cots: List[CotCreate] # A list of cots with their positions
    facilities: List[str] # List of facility_id strings

# UPDATED: Room response now includes the list of cots
class RoomResponse(BaseModel):
    room_id: str
    room_number: str
    floor: str
    room_type: str
    price_per_year: float
    advance_amount: float # Changed from Optional to required to match DB
    gender_preference: str
    room_dimensions: Optional[str] = None
    description: Optional[str] = None
    status: str
    
    # Layout details
    layout_rows: int
    layout_cols: int
    total_cots: int
    
    cots: List[CotResponse]
    facilities: List[Facility]
    
    class Config: from_attributes = True

class RoomUpdate(BaseModel):
    price_per_year: Optional[float] = None
    advance_amount: Optional[float] = None
    room_dimensions: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None # 'Active', 'Inactive', 'Under Maintenance'
    facilities: Optional[List[str]] = None # A new list of facility_ids to replace the old ones
    
    # New fields for full layout editing
    layout_rows: Optional[int] = None
    layout_cols: Optional[int] = None
    cots: Optional[List[CotCreate]] = None

# ==============================================================================
# BOOKING & PAYMENT SCHEMAS
# ==============================================================================

# --- Payment Schemas ---
class PaymentBase(BaseModel):
    amount: float = Field(..., gt=0) # gt=0 ensures the amount is positive
    payment_type: str
    payment_method: str
    notes: Optional[str] = None

class PaymentCreate(PaymentBase):
    booking_id: str

class PaymentResponse(PaymentBase):
    payment_id: str
    booking_id: str
    receipt_number: str
    received_date: datetime
    status: str
    class Config: from_attributes = True


class AdminPaymentHistoryResponse(PaymentResponse):
    # Add context from the database JOINs
    full_name: str
    Registration_number: str
    room_number: str
    class Config: from_attributes = True

# NEW: Response model for the student's view of their own payment history
class StudentPaymentHistoryResponse(PaymentResponse):
    room_number: str
    class Config: from_attributes = True

# --- Booking Schemas ---
# This is for Admins creating a booking FOR a student
class AdminBookingCreate(BaseModel):
    student_id: int
    cot_id: str
    academic_year: str
    check_in_date: date
    emergency_contact_name: str
    emergency_contact_mobile: str
    payment_amount: float = Field(..., gt=0)
    payment_method: str
    payment_type: str
    notes: Optional[str] = None

# This is for a Student creating their OWN booking
class StudentBookingCreate(BaseModel):
    cot_id: str
    academic_year: str
    check_in_date: date
    emergency_contact_name: str
    emergency_contact_mobile: str
    payment_amount: float = Field(..., gt=0)
    payment_method: str
    payment_type: str
    notes: Optional[str] = None

class BookingResponse(BaseModel):
    booking_id: str
    student_id: int
    cot_id: str
    academic_year: str
    check_in_date: date
    emergency_contact_name: str
    emergency_contact_mobile: str
    total_amount_paid: float
    pending_balance: float
    status: str
    total_payment_status: str # New computed field: "Completed" or "Incomplete"
    student: Optional[StudentResponse] = None
    room: Optional[RoomResponse] = None
    payments: List[PaymentResponse] = []
    class Config: from_attributes = True

class BookingStatusUpdate(BaseModel):
    status: str # 'Active', 'Completed', 'Cancelled'


class StudentDashboardSummary(BaseModel):
    total_bookings: int
    successful_payments: int
    total_balance_due: float