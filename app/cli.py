"""
Flask CLI commands for data synchronization.
"""
import click
from sqlalchemy import text
from flask.cli import with_appcontext
from app import get_source_session, get_target_session, source_engine, target_engine
from app.target_models import TargetBase
from app.sync.sync_utils import populate_date_dimension
from app.sync.full_load import run_full_load
from app.sync.incremental import run_incremental_sync
from app.sync.validation import run_validation
import logging
import sys

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('sync.log')
    ]
)

logger = logging.getLogger(__name__)


@click.command('init')
@with_appcontext
def init_db():
    """
    Initialize the analytics database.
    
    Creates all tables, populates date dimension, and verifies connections.
    """
    try:
        click.echo("=" * 80)
        click.echo("INITIALIZING ANALYTICS DATABASE")
        click.echo("=" * 80)
        
        click.echo("\n1. Verifying MySQL connection...")
        try:
            source_session = get_source_session()
            source_session.execute(text("SELECT 1"))
            source_session.close()
            click.echo("   MySQL connection verified")
        except Exception as e:
            click.echo(f"   MySQL connection failed: {str(e)}", err=True)
            return
        
        click.echo("\n2. Creating SQLite database and tables...")
        try:
            TargetBase.metadata.create_all(target_engine)
            click.echo("   All tables created successfully")
        except Exception as e:
            click.echo(f"   Table creation failed: {str(e)}", err=True)
            return
        
        click.echo("\n3. Populating date dimension...")
        try:
            target_session = get_target_session()
            populate_date_dimension(target_session, start_year=2005, end_year=2027)
            target_session.close()
            click.echo("   Date dimension populated")
        except Exception as e:
            click.echo(f"   Date dimension population failed: {str(e)}", err=True)
            return
        
        click.echo("\n" + "=" * 80)
        click.echo("INITIALIZATION COMPLETED SUCCESSFULLY")
        click.echo("=" * 80)
        click.echo("\nNext steps:")
        click.echo("  1. Run 'flask full-load' to load all data")
        click.echo("  2. Run 'flask validate' to verify data integrity")
        
    except Exception as e:
        logger.error(f"Initialization failed: {str(e)}", exc_info=True)
        click.echo(f"\nInitialization failed: {str(e)}", err=True)
        sys.exit(1)


@click.command('full-load')
@with_appcontext
def full_load():
    """
    Perform a complete data load from MySQL to SQLite.
    
    Loads all dimensions, bridges, and facts.
    """
    try:
        click.echo("\n" + "=" * 80)
        click.echo("STARTING FULL LOAD")
        click.echo("=" * 80)
        
        source_session = get_source_session()
        target_session = get_target_session()
        
        success = run_full_load(source_session, target_session)
        
        source_session.close()
        target_session.close()
        
        if success:
            click.echo("\n" + "=" * 80)
            click.echo("FULL LOAD COMPLETED SUCCESSFULLY")
            click.echo("=" * 80)
            click.echo("\nNext steps:")
            click.echo("  1. Run 'flask validate' to verify data integrity")
            click.echo("  2. Run 'flask incremental' for future updates")
        else:
            click.echo("\nFull load failed. Check logs for details.", err=True)
            sys.exit(1)
            
    except Exception as e:
        logger.error(f"Full load command failed: {str(e)}", exc_info=True)
        click.echo(f"\nFull load failed: {str(e)}", err=True)
        sys.exit(1)


@click.command('incremental')
@with_appcontext
def incremental():
    """
    Perform an incremental sync of changed data.
    
    Updates only records that have changed since last sync.
    """
    try:
        click.echo("\n" + "=" * 80)
        click.echo("STARTING INCREMENTAL SYNC")
        click.echo("=" * 80)
        
        source_session = get_source_session()
        target_session = get_target_session()
        
        success = run_incremental_sync(source_session, target_session)
        
        source_session.close()
        target_session.close()
        
        if success:
            click.echo("\n" + "=" * 80)
            click.echo("INCREMENTAL SYNC COMPLETED SUCCESSFULLY")
            click.echo("=" * 80)
            click.echo("\nRun 'flask validate' to verify data integrity")
        else:
            click.echo("\nIncremental sync failed. Check logs for details.", err=True)
            sys.exit(1)
            
    except Exception as e:
        logger.error(f"Incremental sync command failed: {str(e)}", exc_info=True)
        click.echo(f"\nIncremental sync failed: {str(e)}", err=True)
        sys.exit(1)


@click.command('validate')
@click.option('--days', default=30, help='Number of days to validate (default: 30)')
@with_appcontext
def validate(days):
    """
    Validate data consistency between MySQL and SQLite.
    
    Compares counts and totals to ensure data integrity.
    """
    try:
        click.echo("\n" + "=" * 80)
        click.echo(f"STARTING VALIDATION (last {days} days)")
        click.echo("=" * 80)
        
        source_session = get_source_session()
        target_session = get_target_session()
        
        result = run_validation(source_session, target_session, days=days)
        
        source_session.close()
        target_session.close()
        
        click.echo("\n" + result.get_summary())
        
        if result.is_valid():
            click.echo("\nAll validation checks passed!")
        else:
            click.echo(f"\nValidation failed: {result.failed} check(s) failed", err=True)
            sys.exit(1)
            
    except Exception as e:
        logger.error(f"Validation command failed: {str(e)}", exc_info=True)
        click.echo(f"\nValidation failed: {str(e)}", err=True)
        sys.exit(1)
