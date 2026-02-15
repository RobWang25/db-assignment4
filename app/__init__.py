"""
Flask application factory with dual database configuration.
"""
import os
from dotenv import load_dotenv
from flask import Flask
from app.config import Config
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session

# Load environment variables from .env file
load_dotenv()

# Global session factories
SourceSession = None
TargetSession = None

# Engines
source_engine = None
target_engine = None


def create_app(config_class=Config):
    """Create and configure Flask application."""
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    # Initialize database engines and sessions
    init_databases(app)
    
    # Register CLI commands
    from app.cli import init_db, full_load, incremental, validate
    app.cli.add_command(init_db)
    app.cli.add_command(full_load)
    app.cli.add_command(incremental)
    app.cli.add_command(validate)
    
    return app


def init_databases(app):
    """Initialize source and target database engines and sessions."""
    global SourceSession, TargetSession, source_engine, target_engine
    
    # MySQL source engine
    source_engine = create_engine(
        app.config['SQLALCHEMY_SOURCE_URI'],
        pool_pre_ping=True,
        pool_recycle=3600,
        echo=False
    )
    
    # SQLite target engine
    target_engine = create_engine(
        app.config['SQLALCHEMY_TARGET_URI'],
        echo=False
    )
    
    # Create scoped sessions
    SourceSession = scoped_session(
        sessionmaker(bind=source_engine, expire_on_commit=False)
    )
    
    TargetSession = scoped_session(
        sessionmaker(bind=target_engine, expire_on_commit=False)
    )


def get_source_session():
    """Get a source database session."""
    return SourceSession()


def get_target_session():
    """Get a target database session."""
    return TargetSession()
