import db_helper
import security
import getpass # To securely ask for a password without showing it on screen

def main():
    """
    A command-line script to create the first admin user.
    """
    print("--- Create First Admin User ---")
    
    # --- Get Admin Details ---
    full_name = input("Enter full name: ").strip()
    email = input("Enter email address: ").strip()
    
    # Use getpass to hide password input
    password = getpass.getpass("Enter password: ")
    password_confirm = getpass.getpass("Confirm password: ")

    if not all([full_name, email, password]):
        print("\n[Error] All fields are required. Aborting.")
        return
        
    if password != password_confirm:
        print("\n[Error] Passwords do not match. Aborting.")
        return

    # --- Check if Admin Already Exists ---
    if db_helper.get_admin_by_email(email):
        print(f"\n[Error] An admin with the email '{email}' already exists. Aborting.")
        return

    # --- Hash Password and Create Admin ---
    hashed_password = security.get_password_hash(password)
    
    # For the first admin, let's assign the 'admin' role.
    # You could also hardcode a 'super_admin' role if you decide to add that logic back later.
    role = 'admin' 
    
    result = db_helper.add_admin(full_name, email, hashed_password, role)

    if "Error" in result:
        print(f"\n[Failed] Could not create admin. Database error: {result}")
    else:
        print(f"\n[Success] Admin '{full_name}' with email '{email}' created successfully!")


if __name__ == "__main__":
    main()