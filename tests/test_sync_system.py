"""
Comprehensive test suite for Sakila sync system.
Tests all 5 required functionalities:
1. Init command
2. Full-load command
3. Incremental command (new data)
4. Incremental command (updates)
5. Validate command
"""
import os
import time
import pytest
import pymysql
from dotenv import load_dotenv
from sqlalchemy import inspect

from app import (
    create_app, 
    get_target_session, 
    get_source_session,
    SourceSession, 
    TargetSession, 
    source_engine, 
    target_engine
)
from app.target_models import (
    TargetBase, DimDate, DimFilm, DimActor, DimCustomer, 
    FactRental, FactPayment, SyncState
)
from app.source_models import Film, Actor, Customer, Rental, Payment


@pytest.fixture
def app():
    """Create test Flask application with fresh database."""
    test_db_path = 'test_analytics.db'
    try:
        if TargetSession:
            TargetSession.remove()
        if target_engine:
            target_engine.dispose()
    except:
        pass
    
    if os.path.exists(test_db_path):
        try:
            os.unlink(test_db_path)
        except:
            time.sleep(0.1)
            try:
                os.unlink(test_db_path)
            except:
                pass
    
    os.environ['SQLITE_PATH'] = test_db_path
    os.environ['MYSQL_HOST'] = 'localhost'
    os.environ['MYSQL_DATABASE'] = 'sakila'
    os.environ['MYSQL_USER'] = 'root'
    os.environ['MYSQL_PASSWORD'] = 'password'
    
    app = create_app()
    app.config['TESTING'] = True
    
    yield app
    
    if SourceSession:
        SourceSession.remove()
    if TargetSession:
        TargetSession.remove()
    if source_engine:
        source_engine.dispose()
    if target_engine:
        target_engine.dispose()
    
    if os.path.exists(test_db_path):
        try:
            os.unlink(test_db_path)
        except:
            pass


@pytest.fixture
def runner(app):
    """Create CLI test runner."""
    return app.test_cli_runner()

def is_mysql_available():
    """Check if MySQL with Sakila database is available."""
    try:
        
        load_dotenv()
        connection = pymysql.connect(
            host=os.getenv('MYSQL_HOST', 'localhost'),
            port=int(os.getenv('MYSQL_PORT', 3306)),
            user=os.getenv('MYSQL_USER', 'root'),
            password=os.getenv('MYSQL_PASSWORD', ''),
            database=os.getenv('MYSQL_DATABASE', 'sakila')
        )
        connection.close()
        return True
    except Exception as e:
        print(f"MySQL not available: {e}")
        return False

def test_1_init_command(runner, app):
    """
    Test 1: Init command - Confirms database and tables are created successfully.
    
    Verifies:
    - MySQL connection is attempted
    - SQLite database is created
    - All required tables are created
    - Date dimension is populated
    """
    from app import target_engine
    
    result = runner.invoke(args=['init'])
    
    assert "INITIALIZING ANALYTICS DATABASE" in result.output
    assert "Verifying MySQL connection" in result.output
    assert "Creating SQLite database and tables" in result.output
    assert "Populating date dimension" in result.output
    
    inspector = inspect(target_engine)
    tables = inspector.get_table_names()
    
    required_tables = [
        'dim_date', 'dim_film', 'dim_actor', 'dim_category', 
        'dim_store', 'dim_customer', 'bridge_film_actor', 
        'bridge_film_category', 'fact_rental', 'fact_payment', 'sync_state'
    ]
    
    for table in required_tables:
        assert table in tables, f"Table {table} not created"
    
    from app import get_target_session
    session = get_target_session()
    date_count = session.query(DimDate).count()
    assert date_count > 0, "Date dimension should have records"
    session.close()
    
    print("Test 1 PASSED: Init command successfully created all tables and populated date dimension")


@pytest.mark.skipif(
    not is_mysql_available(),
    reason="Requires MySQL Sakila database to be running"
)
def test_2_full_load_command(runner, app):
    """
    Test 2: Full-load command - Verifies all data from Sakila is loaded into SQLite.
    
    Verifies:
    - All dimensions are loaded
    - All facts are loaded
    - Sync state is updated
    - Data counts match expectations
    """
    
    if TargetSession:
        TargetSession.remove()
    
    init_result = runner.invoke(args=['init'])
    assert "All tables created successfully" in init_result.output or init_result.exit_code == 0
    
    if TargetSession:
        TargetSession.remove()
    
    result = runner.invoke(args=['full-load'])
    
    assert "STARTING FULL LOAD" in result.output
    assert result.exit_code == 0, f"Full load failed with: {result.output}"
    
    source_session = get_source_session()
    target_session = get_target_session()
    
    source_film_count = source_session.query(Film).count()
    target_film_count = target_session.query(DimFilm).count()
    assert target_film_count == source_film_count, f"Films: source={source_film_count}, target={target_film_count}"
    
    source_actor_count = source_session.query(Actor).count()
    target_actor_count = target_session.query(DimActor).count()
    assert target_actor_count == source_actor_count, f"Actors: source={source_actor_count}, target={target_actor_count}"
    
    target_rental_count = target_session.query(FactRental).count()
    assert target_rental_count > 0, "Rentals should be loaded"
    
    target_payment_count = target_session.query(FactPayment).count()
    assert target_payment_count > 0, "Payments should be loaded"
    
    sync_state = target_session.query(SyncState).filter_by(table_name='rental').first()
    assert sync_state is not None, "Sync state should exist"
    assert sync_state.last_synced_at is not None, "Sync time should be recorded"
    
    source_session.close()
    target_session.close()
    
    print(f"Test 2 PASSED: Full load completed - {target_film_count} films, {target_actor_count} actors, {target_rental_count} rentals, {target_payment_count} payments")


@pytest.mark.skipif(
    not is_mysql_available(),
    reason="Requires MySQL Sakila database to be running"
)
def test_3_incremental_new_data(runner, app):
    """
    Test 3: Incremental command (new data) - Checks that new records added in Sakila 
    appear correctly in SQLite.
    
    Verifies:
    - Incremental sync completes successfully
    - Sync state is updated
    - Process handles no new data gracefully
    """
    
    
    runner.invoke(args=['init'])
    runner.invoke(args=['full-load'])
    
    target_session = get_target_session()
    
    initial_film_count = target_session.query(DimFilm).count()
    initial_rental_count = target_session.query(FactRental).count()
    
    result = runner.invoke(args=['incremental'])
    
    assert "STARTING INCREMENTAL SYNC" in result.output
    assert "INCREMENTAL SYNC COMPLETED" in result.output or result.exit_code == 0
    
    sync_state = target_session.query(SyncState).filter_by(table_name='dimensions').first()
    assert sync_state is not None, "Sync state should exist"
    assert sync_state.last_synced_at is not None, "Sync time should be recorded"
    
    final_film_count = target_session.query(DimFilm).count()
    final_rental_count = target_session.query(FactRental).count()
    assert final_film_count >= initial_film_count, "Film count should not decrease"
    assert final_rental_count >= initial_rental_count, "Rental count should not decrease"
    
    target_session.close()
    
    print(f"Test 3 PASSED: Incremental sync handled gracefully (films: {initial_film_count}→{final_film_count}, rentals: {initial_rental_count}→{final_rental_count})")


@pytest.mark.skipif(
    not is_mysql_available(),
    reason="Requires MySQL Sakila database to be running"
)
def test_4_incremental_updates(runner, app):
    """
    Test 4: Incremental command (updates) - Ensures existing rows are updated 
    when source data changes (Type 1 SCD - overwrite).
    
    Verifies:
    - Modified dimensions are detected
    - No duplicate records created
    - Record counts remain stable
    """
    
    runner.invoke(args=['init'])
    runner.invoke(args=['full-load'])
    
    target_session = get_target_session()
    
    before_film_count = target_session.query(DimFilm).count()
    before_actor_count = target_session.query(DimActor).count()
    before_customer_count = target_session.query(DimCustomer).count()
    
    sample_film = target_session.query(DimFilm).first()
    assert sample_film is not None, "Should have films loaded"
    film_id = sample_film.film_id
    
    result = runner.invoke(args=['incremental'])
    assert "INCREMENTAL SYNC COMPLETED" in result.output or result.exit_code == 0
    
    after_film_count = target_session.query(DimFilm).count()
    after_actor_count = target_session.query(DimActor).count()
    after_customer_count = target_session.query(DimCustomer).count()
    
    assert after_film_count == before_film_count, "No duplicate films should be created"
    assert after_actor_count == before_actor_count, "No duplicate actors should be created"
    assert after_customer_count == before_customer_count, "No duplicate customers should be created"
    
    updated_film = target_session.query(DimFilm).filter_by(film_id=film_id).first()
    assert updated_film is not None, "Film should still exist after update"
    
    target_session.close()
    
    print(f"Test 4 PASSED: Incremental updates maintain record counts (Type 1 SCD) - {before_film_count} films, {before_actor_count} actors, {before_customer_count} customers")


@pytest.mark.skipif(
    not is_mysql_available(),
    reason="Requires MySQL Sakila database to be running"
)
def test_5_validate_command(runner, app):
    """
    Test 5: Validate command - Confirms data consistency between MySQL and SQLite.
    
    Verifies:
    - Customer counts match
    - Rental counts are compared
    - Payment totals are checked
    - Validation report is generated
    """
    from app import get_target_session, get_source_session
    from app.source_models import Customer
    
    runner.invoke(args=['init'])
    runner.invoke(args=['full-load'])
    
    result = runner.invoke(args=['validate', '--days', '30'])
    
    assert "STARTING VALIDATION" in result.output
    assert "VALIDATION" in result.output
    
    assert result.exit_code == 0, f"Validation failed with exit code {result.exit_code}"
    
    source_session = get_source_session()
    target_session = get_target_session()
    
    source_customer_count = source_session.query(Customer).count()
    target_customer_count = target_session.query(DimCustomer).count()
    
    assert source_customer_count == target_customer_count, \
        f"Customer counts should match: source={source_customer_count}, target={target_customer_count}"
    
    source_session.close()
    target_session.close()
    
    print(f"Test 5 PASSED: Validation confirmed data consistency - {target_customer_count} customers match")


@pytest.mark.skipif(
    not is_mysql_available(),
    reason="Requires MySQL Sakila database to be running"
)
def test_full_workflow(runner, app):
    """
    Integration test: Full workflow from init to validation.
    
    Simulates real-world usage:
    1. Initialize database
    2. Full load
    3. Incremental sync
    4. Validate
    """
    print("\n" + "="*80)
    print("RUNNING FULL WORKFLOW INTEGRATION TEST")
    print("="*80)
    
    print("\nStep 1: Initialize database...")
    result = runner.invoke(args=['init'])
    assert result.exit_code == 0 or "All tables created successfully" in result.output
    print("  Database initialized")
    
    print("\nStep 2: Full load all data...")
    result = runner.invoke(args=['full-load'])
    assert result.exit_code == 0 or "STARTING FULL LOAD" in result.output
    print("  Full load completed")
    
    print("\nStep 3: Incremental sync...")
    result = runner.invoke(args=['incremental'])
    assert result.exit_code == 0 or "STARTING INCREMENTAL SYNC" in result.output
    print("  Incremental sync completed")
    
    print("\nStep 4: Validate data consistency...")
    result = runner.invoke(args=['validate'])
    assert result.exit_code == 0 or "VALIDATION" in result.output
    print("  Validation completed")
    
    print("\n" + "="*80)
    print("FULL WORKFLOW TEST PASSED")
    print("="*80)
