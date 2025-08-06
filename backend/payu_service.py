"""
PayU Payment Gateway Integration Service
Handles PayU payment processing, hash generation, and verification
"""

import hashlib
import uuid
from typing import Dict, Any
from config import settings
import logging

# Setup logger
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger('payu_service')


class PayUService:
    """Service class for PayU payment gateway integration"""

    def __init__(self):
        self.merchant_key = settings.PAYU_MERCHANT_KEY
        self.salt = settings.PAYU_SALT
        self.base_url = settings.PAYU_BASE_URL
        self.success_url = settings.PAYU_SUCCESS_URL
        self.failure_url = settings.PAYU_FAILURE_URL

    def generate_hash(self, data: str) -> str:
        """Generate SHA512 hash for PayU"""
        return hashlib.sha512(data.encode('utf-8')).hexdigest()

    def create_payment_request(self,
                               amount: float,
                               student_email: str,
                               student_name: str,
                               student_phone: str,
                               booking_id: str,
                               product_info: str = "Hostel Room Booking") -> Dict[str, Any]:
        """
        Create PayU payment request with required parameters.
        """
        try:
            txnid = f"HMS_{booking_id}_{uuid.uuid4().hex[:8]}"
            formatted_amount = f"{amount:.2f}"

            # UDFs
            udf1 = booking_id
            udf2 = "HOSTEL_BOOKING"
            udf3 = ""
            udf4 = ""
            udf5 = ""

            # Use plain string (NO JSON, NO escaping)
            productinfo = product_info.strip()

            # Forward hash string
            hash_string = f"{self.merchant_key}|{txnid}|{formatted_amount}|{productinfo}|{student_name}|{student_email}|{udf1}|{udf2}|{udf3}|{udf4}|{udf5}||||||{self.salt}"
            payment_hash = self.generate_hash(hash_string)

            logger.info(f"Creating PayU payment request for booking: {booking_id} with txnid: {txnid}")

            payment_data = {
                "key": self.merchant_key,
                "txnid": txnid,
                "amount": formatted_amount,
                "productinfo": productinfo,
                "firstname": student_name,
                "email": student_email,
                "phone": student_phone,
                "surl": self.success_url,
                "furl": self.failure_url,
                "hash": payment_hash,
                "udf1": udf1,
                "udf2": udf2,
                "udf3": udf3,
                "udf4": udf4,
                "udf5": udf5,
                "action_url": f"{self.base_url}/_payment"
            }

            return payment_data

        except Exception as e:
            logger.error(f"Error creating PayU payment request: {str(e)}")
            raise Exception(f"Failed to create payment request: {str(e)}")

    def verify_payment_response(self, response_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Verify PayU payment response hash.
        """
        try:
            status = response_data.get('status', '')
            txnid = response_data.get('txnid', '')
            amount = response_data.get('amount', '')
            productinfo = response_data.get('productinfo', '').strip()
            firstname = response_data.get('firstname', '')
            email = response_data.get('email', '')
            received_hash = response_data.get('hash', '')
            payuid = response_data.get('mihpayid', '')
            
            # Get all UDFs, defaulting to empty strings if not present
            udf1 = response_data.get('udf1', '')
            udf2 = response_data.get('udf2', '')
            udf3 = response_data.get('udf3', '')
            udf4 = response_data.get('udf4', '')
            udf5 = response_data.get('udf5', '')
            # PayU includes additional fields in the hash calculation which are often empty.
            # We must include them in the correct order.
            udf6 = response_data.get('udf6', '')
            udf7 = response_data.get('udf7', '')
            udf8 = response_data.get('udf8', '')
            udf9 = response_data.get('udf9', '')
            udf10 = response_data.get('udf10', '')

            # The order for the reverse hash string is critical.
            # salt|status|||||udf5|udf4|udf3|udf2|udf1|email|firstname|productinfo|amount|txnid|key
            # Note the additional empty fields between status and the UDFs.
            hash_string = f"{self.salt}|{status}|{udf10}|{udf9}|{udf8}|{udf7}|{udf6}|{udf5}|{udf4}|{udf3}|{udf2}|{udf1}|{email}|{firstname}|{productinfo}|{amount}|{txnid}|{self.merchant_key}"
            
            logger.info(f"STRING BEING HASHED FOR RESPONSE: {hash_string}")
            
            calculated_hash = self.generate_hash(hash_string)
            is_valid = (calculated_hash == received_hash)
            
            logger.info(f"Hash verification result: {'Valid' if is_valid else 'Invalid'}")

            return {
                "is_valid": is_valid,
                "status": status,
                "transaction_id": txnid,
                "payu_id": payuid,
                "booking_id": udf1, # booking_id is in udf1
                "amount": amount,
                "gateway_response": response_data
            }

        except Exception as e:
            logger.error(f"Error verifying PayU payment response: {str(e)}")
            # Return a failure dictionary to ensure the calling function can handle it
            return {
                "is_valid": False,
                "status": "failure",
                "error": str(e),
                "gateway_response": response_data
            }

payu_service = PayUService()
