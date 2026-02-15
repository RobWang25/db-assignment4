"""
ORM models for target SQLite analytics database.
Star schema with dimensions, bridges, and facts.
"""
from sqlalchemy import Column, Integer, String, Date, DECIMAL, TIMESTAMP, Index
from sqlalchemy.orm import declarative_base
from datetime import datetime

TargetBase = declarative_base()

# DIMENSIONS

class DimDate(TargetBase):
    """Date dimension for time-based analysis."""
    __tablename__ = 'dim_date'
    
    date_key = Column(Integer, primary_key=True)
    date = Column(Date, nullable=False, unique=True)
    year = Column(Integer, nullable=False)
    quarter = Column(Integer, nullable=False)
    month = Column(Integer, nullable=False)
    day_of_month = Column(Integer, nullable=False)
    day_of_week = Column(Integer, nullable=False)
    is_weekend = Column(Integer, nullable=False)
    
    __table_args__ = (
        Index('idx_dim_date_date', 'date'),
    )


class DimFilm(TargetBase):
    """Film dimension."""
    __tablename__ = 'dim_film'
    
    film_key = Column(Integer, primary_key=True, autoincrement=True)
    film_id = Column(Integer, nullable=False, unique=True)
    title = Column(String(255), nullable=False)
    rating = Column(String(10))
    length = Column(Integer)
    language = Column(String(20))
    release_year = Column(Integer)
    last_update = Column(TIMESTAMP, nullable=False)
    
    __table_args__ = (
        Index('idx_dim_film_id', 'film_id'),
        Index('idx_dim_film_update', 'last_update'),
    )


class DimActor(TargetBase):
    """Actor dimension."""
    __tablename__ = 'dim_actor'
    
    actor_key = Column(Integer, primary_key=True, autoincrement=True)
    actor_id = Column(Integer, nullable=False, unique=True)
    first_name = Column(String(45), nullable=False)
    last_name = Column(String(45), nullable=False)
    last_update = Column(TIMESTAMP, nullable=False)
    
    # Indexes
    __table_args__ = (
        Index('idx_dim_actor_id', 'actor_id'),
        Index('idx_dim_actor_update', 'last_update'),
    )


class DimCategory(TargetBase):
    """Category dimension."""
    __tablename__ = 'dim_category'
    
    category_key = Column(Integer, primary_key=True, autoincrement=True)
    category_id = Column(Integer, nullable=False, unique=True)
    name = Column(String(25), nullable=False)
    last_update = Column(TIMESTAMP, nullable=False)
    
    __table_args__ = (
        Index('idx_dim_category_id', 'category_id'),
    )


class DimStore(TargetBase):
    """Store dimension."""
    __tablename__ = 'dim_store'
    
    store_key = Column(Integer, primary_key=True, autoincrement=True)
    store_id = Column(Integer, nullable=False, unique=True)
    city = Column(String(50), nullable=False)
    country = Column(String(50), nullable=False)
    last_update = Column(TIMESTAMP, nullable=False)
    
    __table_args__ = (
        Index('idx_dim_store_id', 'store_id'),
    )


class DimCustomer(TargetBase):
    """Customer dimension."""
    __tablename__ = 'dim_customer'
    
    customer_key = Column(Integer, primary_key=True, autoincrement=True)
    customer_id = Column(Integer, nullable=False, unique=True)
    first_name = Column(String(45), nullable=False)
    last_name = Column(String(45), nullable=False)
    active = Column(Integer, nullable=False)
    city = Column(String(50), nullable=False)
    country = Column(String(50), nullable=False)
    last_update = Column(TIMESTAMP, nullable=False)
    
    __table_args__ = (
        Index('idx_dim_customer_id', 'customer_id'),
        Index('idx_dim_customer_update', 'last_update'),
    )

# BRIDGE TABLES

class BridgeFilmActor(TargetBase):
    """Bridge table linking films and actors."""
    __tablename__ = 'bridge_film_actor'
    
    film_key = Column(Integer, nullable=False, primary_key=True)
    actor_key = Column(Integer, nullable=False, primary_key=True)
    
    __table_args__ = (
        Index('idx_bridge_fa_film', 'film_key'),
        Index('idx_bridge_fa_actor', 'actor_key'),
    )


class BridgeFilmCategory(TargetBase):
    """Bridge table linking films and categories."""
    __tablename__ = 'bridge_film_category'
    
    film_key = Column(Integer, nullable=False, primary_key=True)
    category_key = Column(Integer, nullable=False, primary_key=True)
    
    __table_args__ = (
        Index('idx_bridge_fc_film', 'film_key'),
        Index('idx_bridge_fc_category', 'category_key'),
    )

# FACT TABLES

class FactRental(TargetBase):
    """Rental fact table."""
    __tablename__ = 'fact_rental'
    
    fact_rental_key = Column(Integer, primary_key=True, autoincrement=True)
    rental_id = Column(Integer, nullable=False, unique=True)
    date_key_rented = Column(Integer, nullable=False)
    date_key_returned = Column(Integer)
    film_key = Column(Integer, nullable=False)
    store_key = Column(Integer, nullable=False)
    customer_key = Column(Integer, nullable=False)
    staff_id = Column(Integer, nullable=False)
    rental_duration_days = Column(Integer)
    
    __table_args__ = (
        Index('idx_fact_rental_id', 'rental_id'),
        Index('idx_fact_rental_date_rented', 'date_key_rented'),
        Index('idx_fact_rental_film', 'film_key'),
        Index('idx_fact_rental_store', 'store_key'),
        Index('idx_fact_rental_customer', 'customer_key'),
    )


class FactPayment(TargetBase):
    """Payment fact table."""
    __tablename__ = 'fact_payment'
    
    fact_payment_key = Column(Integer, primary_key=True, autoincrement=True)
    payment_id = Column(Integer, nullable=False, unique=True)
    date_key_paid = Column(Integer, nullable=False)
    customer_key = Column(Integer, nullable=False)
    store_key = Column(Integer, nullable=False)
    staff_id = Column(Integer, nullable=False)
    amount = Column(DECIMAL(5, 2), nullable=False)
    
    __table_args__ = (
        Index('idx_fact_payment_id', 'payment_id'),
        Index('idx_fact_payment_date', 'date_key_paid'),
        Index('idx_fact_payment_customer', 'customer_key'),
        Index('idx_fact_payment_store', 'store_key'),
    )

# SYNC STATE TRACKING

class SyncState(TargetBase):
    """Tracks last sync timestamp for each table."""
    __tablename__ = 'sync_state'
    
    table_name = Column(String(50), primary_key=True)
    last_synced_at = Column(TIMESTAMP, nullable=False)
    records_synced = Column(Integer, default=0)
    last_sync_status = Column(String(20), default='success')
    
    def __repr__(self):
        return f"<SyncState(table={self.table_name}, last_sync={self.last_synced_at})>"
