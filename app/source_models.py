"""
ORM models for source MySQL Sakila database.
Read-only models representing the operational database.
"""
from sqlalchemy import Column, Integer, String, DECIMAL, TIMESTAMP, SmallInteger, Text, CHAR, DateTime
from sqlalchemy import ForeignKey, Date, Enum
from sqlalchemy.orm import relationship, declarative_base
from datetime import datetime

SourceBase = declarative_base()


class Language(SourceBase):
    """Language dimension in Sakila."""
    __tablename__ = 'language'
    
    language_id = Column(SmallInteger, primary_key=True)
    name = Column(CHAR(20), nullable=False)
    last_update = Column(TIMESTAMP, default=datetime.utcnow, nullable=False)
    films = relationship('Film', back_populates='language', foreign_keys='Film.language_id')


class Film(SourceBase):
    """Film entity in Sakila."""
    __tablename__ = 'film'
    
    film_id = Column(SmallInteger, primary_key=True)
    title = Column(String(255), nullable=False)
    description = Column(Text)
    release_year = Column(Integer)
    language_id = Column(SmallInteger, ForeignKey('language.language_id'), nullable=False)
    original_language_id = Column(SmallInteger, ForeignKey('language.language_id'))
    rental_duration = Column(SmallInteger, default=3, nullable=False)
    rental_rate = Column(DECIMAL(4, 2), default=4.99, nullable=False)
    length = Column(SmallInteger)
    replacement_cost = Column(DECIMAL(5, 2), default=19.99, nullable=False)
    rating = Column(Enum('G', 'PG', 'PG-13', 'R', 'NC-17'), default='G')
    special_features = Column(String(255))
    last_update = Column(TIMESTAMP, default=datetime.utcnow, nullable=False)
    
    language = relationship('Language', foreign_keys=[language_id], back_populates='films')
    original_language = relationship('Language', foreign_keys=[original_language_id])
    film_actors = relationship('FilmActor', back_populates='film')
    film_categories = relationship('FilmCategory', back_populates='film')
    inventories = relationship('Inventory', back_populates='film')


class Actor(SourceBase):
    """Actor entity in Sakila."""
    __tablename__ = 'actor'
    
    actor_id = Column(SmallInteger, primary_key=True)
    first_name = Column(String(45), nullable=False)
    last_name = Column(String(45), nullable=False)
    last_update = Column(TIMESTAMP, default=datetime.utcnow, nullable=False)
    
    film_actors = relationship('FilmActor', back_populates='actor')


class Category(SourceBase):
    """Category/Genre entity in Sakila."""
    __tablename__ = 'category'
    
    category_id = Column(SmallInteger, primary_key=True)
    name = Column(String(25), nullable=False)
    last_update = Column(TIMESTAMP, default=datetime.utcnow, nullable=False)
    
    film_categories = relationship('FilmCategory', back_populates='category')


class FilmActor(SourceBase):
    """Many-to-many relationship between films and actors."""
    __tablename__ = 'film_actor'
    
    actor_id = Column(SmallInteger, ForeignKey('actor.actor_id'), primary_key=True)
    film_id = Column(SmallInteger, ForeignKey('film.film_id'), primary_key=True)
    last_update = Column(TIMESTAMP, default=datetime.utcnow, nullable=False)
    
    actor = relationship('Actor', back_populates='film_actors')
    film = relationship('Film', back_populates='film_actors')


class FilmCategory(SourceBase):
    """Many-to-many relationship between films and categories."""
    __tablename__ = 'film_category'
    
    film_id = Column(SmallInteger, ForeignKey('film.film_id'), primary_key=True)
    category_id = Column(SmallInteger, ForeignKey('category.category_id'), primary_key=True)
    last_update = Column(TIMESTAMP, default=datetime.utcnow, nullable=False)
    
    film = relationship('Film', back_populates='film_categories')
    category = relationship('Category', back_populates='film_categories')


class Country(SourceBase):
    """Country entity in Sakila."""
    __tablename__ = 'country'
    
    country_id = Column(SmallInteger, primary_key=True)
    country = Column(String(50), nullable=False)
    last_update = Column(TIMESTAMP, default=datetime.utcnow, nullable=False)
    
    cities = relationship('City', back_populates='country')


class City(SourceBase):
    """City entity in Sakila."""
    __tablename__ = 'city'
    
    city_id = Column(SmallInteger, primary_key=True)
    city = Column(String(50), nullable=False)
    country_id = Column(SmallInteger, ForeignKey('country.country_id'), nullable=False)
    last_update = Column(TIMESTAMP, default=datetime.utcnow, nullable=False)
    
    country = relationship('Country', back_populates='cities')
    addresses = relationship('Address', back_populates='city')


class Address(SourceBase):
    """Address entity in Sakila."""
    __tablename__ = 'address'
    
    address_id = Column(SmallInteger, primary_key=True)
    address = Column(String(50), nullable=False)
    address2 = Column(String(50))
    district = Column(String(20), nullable=False)
    city_id = Column(SmallInteger, ForeignKey('city.city_id'), nullable=False)
    postal_code = Column(String(10))
    phone = Column(String(20), nullable=False)
    last_update = Column(TIMESTAMP, default=datetime.utcnow, nullable=False)
    
    city = relationship('City', back_populates='addresses')
    customers = relationship('Customer', back_populates='address')
    staff = relationship('Staff', back_populates='address')
    stores = relationship('Store', back_populates='address')


class Store(SourceBase):
    """Store entity in Sakila."""
    __tablename__ = 'store'
    
    store_id = Column(SmallInteger, primary_key=True)
    manager_staff_id = Column(SmallInteger, ForeignKey('staff.staff_id'), nullable=False)
    address_id = Column(SmallInteger, ForeignKey('address.address_id'), nullable=False)
    last_update = Column(TIMESTAMP, default=datetime.utcnow, nullable=False)
    
    address = relationship('Address', back_populates='stores')
    inventories = relationship('Inventory', back_populates='store')
    staff = relationship('Staff', back_populates='managed_store', foreign_keys=[manager_staff_id])
    customers = relationship('Customer', back_populates='store')


class Staff(SourceBase):
    """Staff entity in Sakila."""
    __tablename__ = 'staff'
    
    staff_id = Column(SmallInteger, primary_key=True)
    first_name = Column(String(45), nullable=False)
    last_name = Column(String(45), nullable=False)
    address_id = Column(SmallInteger, ForeignKey('address.address_id'), nullable=False)
    picture = Column(String(255))
    email = Column(String(50))
    store_id = Column(SmallInteger, ForeignKey('store.store_id'), nullable=False)
    active = Column(SmallInteger, default=1, nullable=False)
    username = Column(String(16), nullable=False)
    password = Column(String(255))
    last_update = Column(TIMESTAMP, default=datetime.utcnow, nullable=False)
    
    address = relationship('Address', back_populates='staff')
    work_store = relationship('Store', foreign_keys=[store_id], backref='employees')
    managed_store = relationship('Store', back_populates='staff', foreign_keys=[Store.manager_staff_id])
    rentals = relationship('Rental', back_populates='staff')
    payments = relationship('Payment', back_populates='staff')


class Customer(SourceBase):
    """Customer entity in Sakila."""
    __tablename__ = 'customer'
    
    customer_id = Column(SmallInteger, primary_key=True)
    store_id = Column(SmallInteger, ForeignKey('store.store_id'), nullable=False)
    first_name = Column(String(45), nullable=False)
    last_name = Column(String(45), nullable=False)
    email = Column(String(50))
    address_id = Column(SmallInteger, ForeignKey('address.address_id'), nullable=False)
    active = Column(SmallInteger, default=1, nullable=False)
    create_date = Column(DateTime, nullable=False)
    last_update = Column(TIMESTAMP, default=datetime.utcnow, nullable=False)
    
    store = relationship('Store', back_populates='customers')
    address = relationship('Address', back_populates='customers')
    rentals = relationship('Rental', back_populates='customer')
    payments = relationship('Payment', back_populates='customer')


class Inventory(SourceBase):
    """Inventory entity in Sakila."""
    __tablename__ = 'inventory'
    
    inventory_id = Column(Integer, primary_key=True)
    film_id = Column(SmallInteger, ForeignKey('film.film_id'), nullable=False)
    store_id = Column(SmallInteger, ForeignKey('store.store_id'), nullable=False)
    last_update = Column(TIMESTAMP, default=datetime.utcnow, nullable=False)
    
    film = relationship('Film', back_populates='inventories')
    store = relationship('Store', back_populates='inventories')
    rentals = relationship('Rental', back_populates='inventory')


class Rental(SourceBase):
    """Rental transaction entity in Sakila."""
    __tablename__ = 'rental'
    
    rental_id = Column(Integer, primary_key=True)
    rental_date = Column(DateTime, nullable=False)
    inventory_id = Column(Integer, ForeignKey('inventory.inventory_id'), nullable=False)
    customer_id = Column(SmallInteger, ForeignKey('customer.customer_id'), nullable=False)
    return_date = Column(DateTime)
    staff_id = Column(SmallInteger, ForeignKey('staff.staff_id'), nullable=False)
    last_update = Column(TIMESTAMP, default=datetime.utcnow, nullable=False)
    
    inventory = relationship('Inventory', back_populates='rentals')
    customer = relationship('Customer', back_populates='rentals')
    staff = relationship('Staff', back_populates='rentals')
    payments = relationship('Payment', back_populates='rental')


class Payment(SourceBase):
    """Payment transaction entity in Sakila."""
    __tablename__ = 'payment'
    
    payment_id = Column(SmallInteger, primary_key=True)
    customer_id = Column(SmallInteger, ForeignKey('customer.customer_id'), nullable=False)
    staff_id = Column(SmallInteger, ForeignKey('staff.staff_id'), nullable=False)
    rental_id = Column(Integer, ForeignKey('rental.rental_id'))
    amount = Column(DECIMAL(5, 2), nullable=False)
    payment_date = Column(DateTime, nullable=False)
    last_update = Column(TIMESTAMP, default=datetime.utcnow, nullable=False)
    
    customer = relationship('Customer', back_populates='payments')
    staff = relationship('Staff', back_populates='payments')
    rental = relationship('Rental', back_populates='payments')
