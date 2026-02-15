"""
Application configuration module.
"""
import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Application configuration from environment variables."""
    
    MYSQL_HOST = os.getenv('MYSQL_HOST', 'localhost')
    MYSQL_PORT = int(os.getenv('MYSQL_PORT', 3306))
    MYSQL_USER = os.getenv('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.getenv('MYSQL_PASSWORD', '')
    MYSQL_DATABASE = os.getenv('MYSQL_DATABASE', 'sakila')
    
    SQLITE_PATH = os.getenv('SQLITE_PATH', 'analytics.db')
    
    VALIDATION_DAYS = int(os.getenv('VALIDATION_DAYS', 30))
    BATCH_SIZE = int(os.getenv('BATCH_SIZE', 1000))
    
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    
    SQLALCHEMY_SOURCE_URI = (
        f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@"
        f"{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DATABASE}"
    )
    
    SQLALCHEMY_TARGET_URI = f"sqlite:///{SQLITE_PATH}"
