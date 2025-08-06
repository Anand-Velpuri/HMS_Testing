from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    """
    Loads application settings from environment variables.
    Create a .env file in the root directory to store these values.
    """
    # --- JWT Settings ---
    SECRET_KEY: str = "default_super_secret_key_for_development"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 24 hours

    # --- PayU Payment Gateway Settings ---
    PAYU_MERCHANT_KEY: str
    PAYU_SALT: str

    PAYU_BASE_URL: str = "https://test.payu.in"  # Use https://secure.payu.in for production
    PAYU_SUCCESS_URL: str = "http://localhost:5173/payment/success"
    PAYU_FAILURE_URL: str = "http://localhost:5173/payment/failure"
    PAYU_CANCEL_URL: str = "http://localhost:5173/payment/cancel"

    # -- Database Settings --
    DB_HOST: str
    DB_PORT: int
    DB_USER: str
    DB_PASSWORD: str
    DB_NAME: str

    class Config:
        env_file = ".env"

# Create a single instance of the settings to be used throughout the app
settings = Settings()