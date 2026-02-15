"""
Incremental synchronization from MySQL to SQLite.
Updates only changed or new records since last sync.
"""
from sqlalchemy import func
from datetime import datetime
from app.source_models import (
    Film, Actor, Category, Store, Customer, Rental, Payment,
    FilmActor, FilmCategory, Inventory
)
from app.target_models import (
    DimFilm, DimActor, DimCategory, DimStore, DimCustomer,
    BridgeFilmActor, BridgeFilmCategory, FactRental, FactPayment
)
from app.sync.sync_utils import (
    get_last_sync_time, update_sync_state, get_or_create_date_key,
    calculate_rental_duration
)
import logging

logger = logging.getLogger(__name__)


def get_surrogate_key(target_session, model_class, natural_key_field, natural_key_value, surrogate_key_field='key'):
    """
    Get surrogate key from natural key.
    
    Args:
        target_session: SQLAlchemy session for target database
        model_class: Target model class (e.g., DimFilm)
        natural_key_field: Name of natural key field (e.g., 'film_id')
        natural_key_value: Value of natural key
        surrogate_key_field: Name of surrogate key field suffix (e.g., 'key' for 'film_key')
        
    Returns:
        Surrogate key value or None
    """
    record = target_session.query(model_class).filter(
        getattr(model_class, natural_key_field) == natural_key_value
    ).first()
    
    if record:
        key_field_name = f"{model_class.__tablename__.replace('dim_', '')}_key"
        return getattr(record, key_field_name)
    
    return None


def sync_dimension_film(source_session, target_session, last_sync):
    """
    Incrementally sync film dimension.
    
    Args:
        source_session: SQLAlchemy session for MySQL
        target_session: SQLAlchemy session for SQLite
        last_sync: datetime of last sync (None for first sync)
        
    Returns:
        Number of records synced
    """
    logger.info("Syncing dim_film")
    
    query = source_session.query(Film)
    if last_sync:
        query = query.filter(Film.last_update > last_sync)
    
    changed_films = query.all()
    synced_count = 0
    
    for film in changed_films:
        existing = target_session.query(DimFilm).filter_by(film_id=film.film_id).first()
        
        if existing:
            existing.title = film.title
            existing.rating = film.rating
            existing.length = film.length
            existing.language = film.language.name if film.language else None
            existing.release_year = film.release_year
            existing.last_update = film.last_update
        else:
            dim_film = DimFilm(
                film_id=film.film_id,
                title=film.title,
                rating=film.rating,
                length=film.length,
                language=film.language.name if film.language else None,
                release_year=film.release_year,
                last_update=film.last_update
            )
            target_session.add(dim_film)
        
        synced_count += 1
    
    target_session.flush()
    logger.info(f"Synced {synced_count} films")
    return synced_count


def sync_dimension_actor(source_session, target_session, last_sync):
    """Incrementally sync actor dimension."""
    logger.info("Syncing dim_actor")
    
    query = source_session.query(Actor)
    if last_sync:
        query = query.filter(Actor.last_update > last_sync)
    
    changed_actors = query.all()
    synced_count = 0
    
    for actor in changed_actors:
        existing = target_session.query(DimActor).filter_by(actor_id=actor.actor_id).first()
        
        if existing:
            existing.first_name = actor.first_name
            existing.last_name = actor.last_name
            existing.last_update = actor.last_update
        else:
            dim_actor = DimActor(
                actor_id=actor.actor_id,
                first_name=actor.first_name,
                last_name=actor.last_name,
                last_update=actor.last_update
            )
            target_session.add(dim_actor)
        
        synced_count += 1
    
    target_session.flush()
    logger.info(f"Synced {synced_count} actors")
    return synced_count


def sync_dimension_category(source_session, target_session, last_sync):
    """Incrementally sync category dimension."""
    logger.info("Syncing dim_category")
    
    query = source_session.query(Category)
    if last_sync:
        query = query.filter(Category.last_update > last_sync)
    
    changed_categories = query.all()
    synced_count = 0
    
    for category in changed_categories:
        existing = target_session.query(DimCategory).filter_by(category_id=category.category_id).first()
        
        if existing:
            existing.name = category.name
            existing.last_update = category.last_update
        else:
            dim_category = DimCategory(
                category_id=category.category_id,
                name=category.name,
                last_update=category.last_update
            )
            target_session.add(dim_category)
        
        synced_count += 1
    
    target_session.flush()
    logger.info(f"Synced {synced_count} categories")
    return synced_count


def sync_dimension_store(source_session, target_session, last_sync):
    """Incrementally sync store dimension."""
    logger.info("Syncing dim_store")
    
    query = source_session.query(Store)
    if last_sync:
        query = query.filter(Store.last_update > last_sync)
    
    changed_stores = query.all()
    synced_count = 0
    
    for store in changed_stores:
        city_name = store.address.city.city if store.address and store.address.city else 'Unknown'
        country_name = store.address.city.country.country if store.address and store.address.city and store.address.city.country else 'Unknown'
        
        existing = target_session.query(DimStore).filter_by(store_id=store.store_id).first()
        
        if existing:
            existing.city = city_name
            existing.country = country_name
            existing.last_update = store.last_update
        else:
            dim_store = DimStore(
                store_id=store.store_id,
                city=city_name,
                country=country_name,
                last_update=store.last_update
            )
            target_session.add(dim_store)
        
        synced_count += 1
    
    target_session.flush()
    logger.info(f"Synced {synced_count} stores")
    return synced_count


def sync_dimension_customer(source_session, target_session, last_sync):
    """Incrementally sync customer dimension."""
    logger.info("Syncing dim_customer")
    
    query = source_session.query(Customer)
    if last_sync:
        query = query.filter(Customer.last_update > last_sync)
    
    changed_customers = query.all()
    synced_count = 0
    
    for customer in changed_customers:
        city_name = customer.address.city.city if customer.address and customer.address.city else 'Unknown'
        country_name = customer.address.city.country.country if customer.address and customer.address.city and customer.address.city.country else 'Unknown'
        
        existing = target_session.query(DimCustomer).filter_by(customer_id=customer.customer_id).first()
        
        if existing:
            existing.first_name = customer.first_name
            existing.last_name = customer.last_name
            existing.active = customer.active
            existing.city = city_name
            existing.country = country_name
            existing.last_update = customer.last_update
        else:
            dim_customer = DimCustomer(
                customer_id=customer.customer_id,
                first_name=customer.first_name,
                last_name=customer.last_name,
                active=customer.active,
                city=city_name,
                country=country_name,
                last_update=customer.last_update
            )
            target_session.add(dim_customer)
        
        synced_count += 1
    
    target_session.flush()
    logger.info(f"Synced {synced_count} customers")
    return synced_count


def sync_fact_rental(source_session, target_session, last_sync):
    """Incrementally sync rental facts."""
    logger.info("Syncing fact_rental")
    
    query = source_session.query(Rental)
    if last_sync:
        query = query.filter(Rental.rental_date > last_sync)
    
    new_rentals = query.all()
    synced_count = 0
    
    for rental in new_rentals:
        existing = target_session.query(FactRental).filter_by(rental_id=rental.rental_id).first()
        
        if existing:
            existing.date_key_returned = get_or_create_date_key(target_session, rental.return_date)
            existing.rental_duration_days = calculate_rental_duration(rental.rental_date, rental.return_date)
        else:
            film_id = rental.inventory.film_id if rental.inventory else None
            film_key = get_surrogate_key(target_session, DimFilm, 'film_id', film_id)
            
            store_id = rental.inventory.store_id if rental.inventory else None
            store_key = get_surrogate_key(target_session, DimStore, 'store_id', store_id)
            
            customer_key = get_surrogate_key(target_session, DimCustomer, 'customer_id', rental.customer_id)
            
            if film_key and store_key and customer_key:
                fact_rental = FactRental(
                    rental_id=rental.rental_id,
                    date_key_rented=get_or_create_date_key(target_session, rental.rental_date),
                    date_key_returned=get_or_create_date_key(target_session, rental.return_date),
                    film_key=film_key,
                    store_key=store_key,
                    customer_key=customer_key,
                    staff_id=rental.staff_id,
                    rental_duration_days=calculate_rental_duration(rental.rental_date, rental.return_date)
                )
                target_session.add(fact_rental)
                synced_count += 1
    
    target_session.flush()
    logger.info(f"Synced {synced_count} rental facts")
    return synced_count


def sync_fact_payment(source_session, target_session, last_sync):
    """Incrementally sync payment facts."""
    logger.info("Syncing fact_payment")
    query = source_session.query(Payment)
    if last_sync:
        query = query.filter(Payment.payment_date > last_sync)
    
    new_payments = query.all()
    synced_count = 0
    
    for payment in new_payments:
        existing = target_session.query(FactPayment).filter_by(payment_id=payment.payment_id).first()
        
        if not existing:
            customer_key = get_surrogate_key(target_session, DimCustomer, 'customer_id', payment.customer_id)
            customer = source_session.query(Customer).filter_by(customer_id=payment.customer_id).first()
            store_key = get_surrogate_key(target_session, DimStore, 'store_id', customer.store_id) if customer else None
            
            if customer_key and store_key:
                fact_payment = FactPayment(
                    payment_id=payment.payment_id,
                    date_key_paid=get_or_create_date_key(target_session, payment.payment_date),
                    customer_key=customer_key,
                    store_key=store_key,
                    staff_id=payment.staff_id,
                    amount=payment.amount
                )
                target_session.add(fact_payment)
                synced_count += 1
    
    target_session.flush()
    logger.info(f"Synced {synced_count} payment facts")
    return synced_count


def run_incremental_sync(source_session, target_session):
    """
    Execute incremental synchronization.
    
    Args:
        source_session: SQLAlchemy session for MySQL
        target_session: SQLAlchemy session for SQLite
        
    Returns:
        True if successful, False otherwise
    """
    try:
        logger.info("=" * 80)
        logger.info("STARTING INCREMENTAL SYNC")
        logger.info("=" * 80)
        
        last_dim_sync = get_last_sync_time(target_session, 'dimensions')
        last_rental_sync = get_last_sync_time(target_session, 'rental')
        last_payment_sync = get_last_sync_time(target_session, 'payment')
        
        logger.info(f"Last dimension sync: {last_dim_sync}")
        logger.info(f"Last rental sync: {last_rental_sync}")
        logger.info(f"Last payment sync: {last_payment_sync}")
        
        total_synced = 0
        total_synced += sync_dimension_film(source_session, target_session, last_dim_sync)
        total_synced += sync_dimension_actor(source_session, target_session, last_dim_sync)
        total_synced += sync_dimension_category(source_session, target_session, last_dim_sync)
        total_synced += sync_dimension_store(source_session, target_session, last_dim_sync)
        total_synced += sync_dimension_customer(source_session, target_session, last_dim_sync)
        
        target_session.commit()
        
        film_max = source_session.query(func.max(Film.last_update)).scalar() or datetime.min
        actor_max = source_session.query(func.max(Actor.last_update)).scalar() or datetime.min
        category_max = source_session.query(func.max(Category.last_update)).scalar() or datetime.min
        store_max = source_session.query(func.max(Store.last_update)).scalar() or datetime.min
        customer_max = source_session.query(func.max(Customer.last_update)).scalar() or datetime.min

        max_dim_update = max(film_max, actor_max, category_max, store_max, customer_max)
        
        update_sync_state(target_session, 'dimensions', max_dim_update, total_synced)
        
        rental_synced = sync_fact_rental(source_session, target_session, last_rental_sync)
        payment_synced = sync_fact_payment(source_session, target_session, last_payment_sync)
        
        target_session.commit()
        
        max_rental_date = source_session.query(func.max(Rental.rental_date)).scalar()
        max_payment_date = source_session.query(func.max(Payment.payment_date)).scalar()
        
        update_sync_state(target_session, 'rental', max_rental_date, rental_synced)
        update_sync_state(target_session, 'payment', max_payment_date, payment_synced)
        
        target_session.commit()
        
        logger.info("=" * 80)
        logger.info(f"INCREMENTAL SYNC COMPLETED")
        logger.info(f"Total dimensions synced: {total_synced}")
        logger.info(f"Rentals synced: {rental_synced}")
        logger.info(f"Payments synced: {payment_synced}")
        logger.info("=" * 80)
        
        return True
        
    except Exception as e:
        logger.error(f"Incremental sync failed: {str(e)}", exc_info=True)
        target_session.rollback()
        return False
