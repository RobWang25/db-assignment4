"""
Full load synchronization from MySQL to SQLite.
Loads all data from Sakila into the analytics database.
"""
from sqlalchemy import func
from app.source_models import (
    Film, Language, Actor, Category, FilmActor, FilmCategory,
    Store, Customer, Address, City, Country, Rental, Payment, Inventory
)
from app.target_models import (
    DimFilm, DimActor, DimCategory, DimStore, DimCustomer,
    BridgeFilmActor, BridgeFilmCategory, FactRental, FactPayment, SyncState
)
from app.sync.sync_utils import (
    get_or_create_date_key, update_sync_state, calculate_rental_duration, batch_iterator
)
import logging

logger = logging.getLogger(__name__)


def reset_target_for_full_load(target_session):
    """
    Clear target warehouse tables before a full reload.

    Keeps dim_date intact because it is managed by the init command and reused.
    """
    logger.info("Resetting target tables for full load")

    target_session.query(FactRental).delete(synchronize_session=False)
    target_session.query(FactPayment).delete(synchronize_session=False)
    target_session.query(BridgeFilmActor).delete(synchronize_session=False)
    target_session.query(BridgeFilmCategory).delete(synchronize_session=False)

    target_session.query(DimFilm).delete(synchronize_session=False)
    target_session.query(DimActor).delete(synchronize_session=False)
    target_session.query(DimCategory).delete(synchronize_session=False)
    target_session.query(DimStore).delete(synchronize_session=False)
    target_session.query(DimCustomer).delete(synchronize_session=False)
    target_session.query(SyncState).delete(synchronize_session=False)

    target_session.commit()
    logger.info("Target tables reset completed")


def full_load_dimensions(source_session, target_session):
    """
    Load all dimension tables from source to target.
    
    Args:
        source_session: SQLAlchemy session for MySQL
        target_session: SQLAlchemy session for SQLite
        
    Returns:
        Dictionary mapping natural keys to surrogate keys for each dimension
    """
    logger.info("Starting full load of dimensions")
    
    key_mappings = {
        'film': {},
        'actor': {},
        'category': {},
        'store': {},
        'customer': {}
    }
    
    logger.info("Loading dim_film")
    films = source_session.query(Film).all()
    
    for film in films:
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
        target_session.flush()
        key_mappings['film'][film.film_id] = dim_film.film_key
    
    logger.info(f"Loaded {len(films)} films")
    logger.info("Loading dim_actor")
    actors = source_session.query(Actor).all()
    
    for actor in actors:
        dim_actor = DimActor(
            actor_id=actor.actor_id,
            first_name=actor.first_name,
            last_name=actor.last_name,
            last_update=actor.last_update
        )
        target_session.add(dim_actor)
        target_session.flush()
        key_mappings['actor'][actor.actor_id] = dim_actor.actor_key
    
    logger.info(f"Loaded {len(actors)} actors")
    logger.info("Loading dim_category")
    categories = source_session.query(Category).all()
    
    for category in categories:
        dim_category = DimCategory(
            category_id=category.category_id,
            name=category.name,
            last_update=category.last_update
        )
        target_session.add(dim_category)
        target_session.flush()
        key_mappings['category'][category.category_id] = dim_category.category_key
    
    logger.info(f"Loaded {len(categories)} categories")
    logger.info("Loading dim_store")
    stores = source_session.query(Store).all()
    
    for store in stores:
        city_name = store.address.city.city if store.address and store.address.city else 'Unknown'
        country_name = store.address.city.country.country if store.address and store.address.city and store.address.city.country else 'Unknown'
        
        dim_store = DimStore(
            store_id=store.store_id,
            city=city_name,
            country=country_name,
            last_update=store.last_update
        )
        target_session.add(dim_store)
        target_session.flush()
        key_mappings['store'][store.store_id] = dim_store.store_key
    
    logger.info(f"Loaded {len(stores)} stores")
    logger.info("Loading dim_customer")
    customers = source_session.query(Customer).all()
    
    for customer in customers:
        city_name = customer.address.city.city if customer.address and customer.address.city else 'Unknown'
        country_name = customer.address.city.country.country if customer.address and customer.address.city and customer.address.city.country else 'Unknown'
        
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
        target_session.flush()
        key_mappings['customer'][customer.customer_id] = dim_customer.customer_key
    
    logger.info(f"Loaded {len(customers)} customers")
    
    target_session.commit()
    logger.info("Dimensions loaded successfully")
    
    return key_mappings


def full_load_bridges(source_session, target_session, key_mappings):
    """
    Load all bridge tables from source to target.
    
    Args:
        source_session: SQLAlchemy session for MySQL
        target_session: SQLAlchemy session for SQLite
        key_mappings: Dictionary of natural key to surrogate key mappings
    """
    logger.info("Starting full load of bridge tables")
    logger.info("Loading bridge_film_actor")
    film_actors = source_session.query(FilmActor).all()
    
    bridge_batch = []
    for fa in film_actors:
        film_key = key_mappings['film'].get(fa.film_id)
        actor_key = key_mappings['actor'].get(fa.actor_id)
        
        if film_key and actor_key:
            bridge = BridgeFilmActor(
                film_key=film_key,
                actor_key=actor_key
            )
            bridge_batch.append(bridge)
    
    target_session.bulk_save_objects(bridge_batch)
    logger.info(f"Loaded {len(bridge_batch)} film-actor relationships")
    logger.info("Loading bridge_film_category")
    film_categories = source_session.query(FilmCategory).all()
    
    bridge_batch = []
    for fc in film_categories:
        film_key = key_mappings['film'].get(fc.film_id)
        category_key = key_mappings['category'].get(fc.category_id)
        
        if film_key and category_key:
            bridge = BridgeFilmCategory(
                film_key=film_key,
                category_key=category_key
            )
            bridge_batch.append(bridge)
    
    target_session.bulk_save_objects(bridge_batch)
    logger.info(f"Loaded {len(bridge_batch)} film-category relationships")
    
    target_session.commit()
    logger.info("Bridge tables loaded successfully")


def full_load_facts(source_session, target_session, key_mappings):
    """
    Load all fact tables from source to target.
    
    Args:
        source_session: SQLAlchemy session for MySQL
        target_session: SQLAlchemy session for SQLite
        key_mappings: Dictionary of natural key to surrogate key mappings
    """
    logger.info("Starting full load of fact tables")
    logger.info("Loading fact_rental")
    rentals_query = source_session.query(Rental).order_by(Rental.rental_id)
    
    rental_count = 0
    for batch in batch_iterator(rentals_query, batch_size=1000):
        fact_batch = []
        
        for rental in batch:
            film_id = rental.inventory.film_id if rental.inventory else None
            film_key = key_mappings['film'].get(film_id)

            store_id = rental.inventory.store_id if rental.inventory else None
            store_key = key_mappings['store'].get(store_id)
            
            customer_key = key_mappings['customer'].get(rental.customer_id)
            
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
                fact_batch.append(fact_rental)
        
        target_session.bulk_save_objects(fact_batch)
        target_session.flush()
        rental_count += len(fact_batch)
    
    logger.info(f"Loaded {rental_count} rental facts")
    logger.info("Loading fact_payment")
    payments_query = source_session.query(Payment).order_by(Payment.payment_id)
    
    payment_count = 0
    for batch in batch_iterator(payments_query, batch_size=1000):
        fact_batch = []
        
        for payment in batch:
            customer_key = key_mappings['customer'].get(payment.customer_id)
            customer = source_session.query(Customer).filter_by(customer_id=payment.customer_id).first()
            store_key = key_mappings['store'].get(customer.store_id) if customer else None
            
            if customer_key and store_key:
                fact_payment = FactPayment(
                    payment_id=payment.payment_id,
                    date_key_paid=get_or_create_date_key(target_session, payment.payment_date),
                    customer_key=customer_key,
                    store_key=store_key,
                    staff_id=payment.staff_id,
                    amount=payment.amount
                )
                fact_batch.append(fact_payment)
        
        target_session.bulk_save_objects(fact_batch)
        target_session.flush()
        payment_count += len(fact_batch)
    
    logger.info(f"Loaded {payment_count} payment facts")
    
    target_session.commit()
    logger.info("Fact tables loaded successfully")

    max_rental_update = source_session.query(func.max(Rental.last_update)).scalar()
    max_payment_update = source_session.query(func.max(Payment.last_update)).scalar()
    
    update_sync_state(target_session, 'rental', max_rental_update, rental_count)
    update_sync_state(target_session, 'payment', max_payment_update, payment_count)
    
    target_session.commit()


def run_full_load(source_session, target_session):
    """
    Execute complete full load process.
    
    Args:
        source_session: SQLAlchemy session for MySQL
        target_session: SQLAlchemy session for SQLite
        
    Returns:
        True if successful, False otherwise
    """
    try:
        logger.info("=" * 80)
        logger.info("STARTING FULL LOAD")
        logger.info("=" * 80)

        reset_target_for_full_load(target_session)
        key_mappings = full_load_dimensions(source_session, target_session)
        full_load_bridges(source_session, target_session, key_mappings)
        full_load_facts(source_session, target_session, key_mappings)
        
        logger.info("=" * 80)
        logger.info("FULL LOAD COMPLETED SUCCESSFULLY")
        logger.info("=" * 80)
        
        return True
        
    except Exception as e:
        logger.error(f"Full load failed: {str(e)}", exc_info=True)
        target_session.rollback()
        return False
