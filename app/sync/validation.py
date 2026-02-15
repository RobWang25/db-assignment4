"""
Data validation module to ensure consistency between source and target.
Compares record counts and aggregates between MySQL and SQLite.
"""
from sqlalchemy import func
from datetime import datetime, timedelta
from app.source_models import Rental, Payment, Customer
from app.target_models import FactRental, FactPayment, DimCustomer
import logging

logger = logging.getLogger(__name__)


class ValidationResult:
    """Container for validation results."""
    
    def __init__(self):
        self.checks = []
        self.passed = 0
        self.failed = 0
        
    def add_check(self, name, source_value, target_value, passed, message=""):
        """Add a validation check result."""
        self.checks.append({
            'name': name,
            'source': source_value,
            'target': target_value,
            'passed': passed,
            'message': message
        })
        
        if passed:
            self.passed += 1
        else:
            self.failed += 1
    
    def is_valid(self):
        """Return True if all checks passed."""
        return self.failed == 0
    
    def get_summary(self):
        """Get a summary string of validation results."""
        lines = []
        lines.append("=" * 80)
        lines.append("VALIDATION REPORT")
        lines.append("=" * 80)
        
        for check in self.checks:
            status = "PASS" if check['passed'] else "✗ FAIL"
            lines.append(f"\n{status}: {check['name']}")
            lines.append(f"  Source: {check['source']}")
            lines.append(f"  Target: {check['target']}")
            if check['message']:
                lines.append(f"  Note: {check['message']}")
        
        lines.append("\n" + "=" * 80)
        lines.append(f"SUMMARY: {self.passed} passed, {self.failed} failed")
        lines.append("=" * 80)
        
        return "\n".join(lines)


def validate_rental_counts(source_session, target_session, days=30):
    """
    Validate rental counts between source and target.
    
    Args:
        source_session: SQLAlchemy session for MySQL
        target_session: SQLAlchemy session for SQLite
        days: Number of days to look back (default 30)
        
    Returns:
        Tuple of (source_count, target_count, passed)
    """
    cutoff_date = datetime.now() - timedelta(days=days)
    
    source_count = source_session.query(func.count(Rental.rental_id)).filter(
        Rental.rental_date >= cutoff_date
    ).scalar()
    
    cutoff_key = int(cutoff_date.strftime('%Y%m%d'))
    target_count = target_session.query(func.count(FactRental.rental_id)).filter(
        FactRental.date_key_rented >= cutoff_key
    ).scalar()
    
    # Allow small discrepancy (< 1%)
    passed = abs(source_count - target_count) <= max(1, source_count * 0.01)
    
    return source_count, target_count, passed


def validate_payment_counts(source_session, target_session, days=30):
    """
    Validate payment counts between source and target.
    
    Args:
        source_session: SQLAlchemy session for MySQL
        target_session: SQLAlchemy session for SQLite
        days: Number of days to look back
        
    Returns:
        Tuple of (source_count, target_count, passed)
    """
    cutoff_date = datetime.now() - timedelta(days=days)
    
    source_count = source_session.query(func.count(Payment.payment_id)).filter(
        Payment.payment_date >= cutoff_date
    ).scalar()
    
    cutoff_key = int(cutoff_date.strftime('%Y%m%d'))
    target_count = target_session.query(func.count(FactPayment.payment_id)).filter(
        FactPayment.date_key_paid >= cutoff_key
    ).scalar()
    
    # Allow small discrepancy (< 1%)
    passed = abs(source_count - target_count) <= max(1, source_count * 0.01)
    
    return source_count, target_count, passed


def validate_payment_totals_by_store(source_session, target_session, days=30):
    """
    Validate total payment amounts by store.
    
    Args:
        source_session: SQLAlchemy session for MySQL
        target_session: SQLAlchemy session for SQLite
        days: Number of days to look back
        
    Returns:
        Dictionary of results per store
    """
    cutoff_date = datetime.now() - timedelta(days=days)
    
    source_totals = {}
    source_results = source_session.query(
        Customer.store_id,
        func.sum(Payment.amount).label('total')
    ).join(
        Customer, Payment.customer_id == Customer.customer_id
    ).filter(
        Payment.payment_date >= cutoff_date
    ).group_by(
        Customer.store_id
    ).all()
    
    for store_id, total in source_results:
        source_totals[store_id] = float(total) if total else 0.0
    
    target_totals = {}
    cutoff_key = int(cutoff_date.strftime('%Y%m%d'))
    
    from app.target_models import DimStore
    
    target_results = target_session.query(
        DimStore.store_id,
        func.sum(FactPayment.amount).label('total')
    ).join(
        DimStore, FactPayment.store_key == DimStore.store_key
    ).filter(
        FactPayment.date_key_paid >= cutoff_key
    ).group_by(
        DimStore.store_id
    ).all()
    
    for store_id, total in target_results:
        target_totals[store_id] = float(total) if total else 0.0
    
    results = {}
    all_stores = set(source_totals.keys()) | set(target_totals.keys())
    
    for store_id in all_stores:
        source_total = source_totals.get(store_id, 0.0)
        target_total = target_totals.get(store_id, 0.0)
        
        # Allow 1 cent difference due to rounding
        passed = abs(source_total - target_total) < 0.02
        
        results[store_id] = {
            'source': source_total,
            'target': target_total,
            'passed': passed
        }
    
    return results


def validate_customer_counts(source_session, target_session):
    """
    Validate total customer counts.
    
    Args:
        source_session: SQLAlchemy session for MySQL
        target_session: SQLAlchemy session for SQLite
        
    Returns:
        Tuple of (source_count, target_count, passed)
    """
    source_count = source_session.query(func.count(Customer.customer_id)).scalar()
    target_count = target_session.query(func.count(DimCustomer.customer_id)).scalar()
    
    passed = source_count == target_count
    
    return source_count, target_count, passed


def run_validation(source_session, target_session, days=30):
    """
    Execute complete validation suite.
    
    Args:
        source_session: SQLAlchemy session for MySQL
        target_session: SQLAlchemy session for SQLite
        days: Number of days to look back for time-based checks
        
    Returns:
        ValidationResult object
    """
    logger.info("=" * 80)
    logger.info(f"STARTING VALIDATION (last {days} days)")
    logger.info("=" * 80)
    
    result = ValidationResult()
    
    try:
        logger.info("Validating customer counts...")
        source_cust, target_cust, passed = validate_customer_counts(source_session, target_session)
        result.add_check(
            "Total Customer Count",
            source_cust,
            target_cust,
            passed,
            "Dimension table validation"
        )
        
        logger.info(f"Validating rental counts (last {days} days)...")
        source_rentals, target_rentals, passed = validate_rental_counts(
            source_session, target_session, days
        )
        result.add_check(
            f"Rental Count (last {days} days)",
            source_rentals,
            target_rentals,
            passed,
            "Fact table validation"
        )
        
        logger.info(f"Validating payment counts (last {days} days)...")
        source_payments, target_payments, passed = validate_payment_counts(
            source_session, target_session, days
        )
        result.add_check(
            f"Payment Count (last {days} days)",
            source_payments,
            target_payments,
            passed,
            "Fact table validation"
        )
        
        logger.info(f"Validating payment totals by store (last {days} days)...")
        store_results = validate_payment_totals_by_store(source_session, target_session, days)
        
        for store_id, store_data in store_results.items():
            result.add_check(
                f"Payment Total - Store {store_id}",
                f"${store_data['source']:.2f}",
                f"${store_data['target']:.2f}",
                store_data['passed'],
                "Revenue validation by store"
            )
        
        logger.info("Validation complete")
        
    except Exception as e:
        logger.error(f"Validation failed: {str(e)}", exc_info=True)
        result.add_check(
            "Validation Process",
            "N/A",
            "N/A",
            False,
            f"Error: {str(e)}"
        )
    
    return result
