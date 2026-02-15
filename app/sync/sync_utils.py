"""
Utility functions for data synchronization.
"""
from datetime import datetime, date, timedelta
from sqlalchemy import func
from app.target_models import DimDate, SyncState
import logging

logger = logging.getLogger(__name__)


def date_to_key(dt):
    """
    Convert a date or datetime to YYYYMMDD integer format.
    
    Args:
        dt: datetime, date, or None
        
    Returns:
        Integer in YYYYMMDD format or None
    """
    if dt is None:
        return None
    
    if isinstance(dt, datetime):
        dt = dt.date()
    
    return int(dt.strftime('%Y%m%d'))


def get_or_create_date_key(target_session, dt):
    """
    Get or create a date dimension record and return its key.
    
    Args:
        target_session: SQLAlchemy session for target database
        dt: datetime or date object
        
    Returns:
        Integer date_key in YYYYMMDD format
    """
    if dt is None:
        return None
    
    if isinstance(dt, datetime):
        dt = dt.date()
    
    date_key = date_to_key(dt)
    
    existing = target_session.query(DimDate).filter_by(date_key=date_key).first()
    
    if not existing:
        dim_date = DimDate(
            date_key=date_key,
            date=dt,
            year=dt.year,
            quarter=(dt.month - 1) // 3 + 1,
            month=dt.month,
            day_of_month=dt.day,
            day_of_week=dt.weekday(),
            is_weekend=1 if dt.weekday() >= 5 else 0
        )
        target_session.add(dim_date)
        target_session.flush()
    
    return date_key


def populate_date_dimension(target_session, start_year=2005, end_year=2027):
    """
    Pre-populate date dimension with a range of dates.
    
    Args:
        target_session: SQLAlchemy session for target database
        start_year: Starting year (default 2005 for Sakila data)
        end_year: Ending year (default 2027 for future dates)
    """
    logger.info(f"Populating date dimension from {start_year} to {end_year}")
    
    start_date = date(start_year, 1, 1)
    end_date = date(end_year, 12, 31)
    
    current_date = start_date
    batch = []
    
    while current_date <= end_date:
        date_key = date_to_key(current_date)
        exists = target_session.query(DimDate).filter_by(date_key=date_key).first()
        
        if not exists:
            dim_date = DimDate(
                date_key=date_key,
                date=current_date,
                year=current_date.year,
                quarter=(current_date.month - 1) // 3 + 1,
                month=current_date.month,
                day_of_month=current_date.day,
                day_of_week=current_date.weekday(),
                is_weekend=1 if current_date.weekday() >= 5 else 0
            )
            batch.append(dim_date)
        
        current_date += timedelta(days=1)
        
        if len(batch) >= 1000:
            target_session.bulk_save_objects(batch)
            target_session.flush()
            batch = []
    
    if batch:
        target_session.bulk_save_objects(batch)
        target_session.flush()
    
    target_session.commit()
    logger.info("Date dimension populated successfully")


def get_last_sync_time(target_session, table_name):
    """
    Get the last sync timestamp for a table.
    
    Args:
        target_session: SQLAlchemy session for target database
        table_name: Name of the table
        
    Returns:
        datetime or None if never synced
    """
    sync_state = target_session.query(SyncState).filter_by(table_name=table_name).first()
    
    if sync_state:
        return sync_state.last_synced_at
    
    return None


def update_sync_state(target_session, table_name, timestamp=None, records_synced=0, status='success'):
    """
    Update or create sync state for a table.
    
    Args:
        target_session: SQLAlchemy session for target database
        table_name: Name of the table
        timestamp: Sync timestamp (defaults to now)
        records_synced: Number of records synced
        status: Sync status ('success' or 'failed')
    """
    if timestamp is None:
        timestamp = datetime.utcnow()
    
    sync_state = target_session.query(SyncState).filter_by(table_name=table_name).first()
    
    if sync_state:
        sync_state.last_synced_at = timestamp
        sync_state.records_synced = records_synced
        sync_state.last_sync_status = status
    else:
        sync_state = SyncState(
            table_name=table_name,
            last_synced_at=timestamp,
            records_synced=records_synced,
            last_sync_status=status
        )
        target_session.add(sync_state)
    
    target_session.flush()


def calculate_rental_duration(rental_date, return_date):
    """
    Calculate rental duration in days.
    
    Args:
        rental_date: datetime when rented
        return_date: datetime when returned (can be None)
        
    Returns:
        Integer days or None
    """
    if rental_date and return_date:
        delta = return_date - rental_date
        return delta.days
    
    return None


def batch_iterator(query, batch_size=1000):
    """
    Iterate over query results in batches.
    
    Args:
        query: SQLAlchemy query object
        batch_size: Number of records per batch
        
    Yields:
        Lists of records
    """
    offset = 0
    
    while True:
        batch = query.limit(batch_size).offset(offset).all()
        
        if not batch:
            break
        
        yield batch
        offset += batch_size
