# Sakila Analytics Data Sync

A data synchronization system that syncs data from MySQL (Sakila operational database) to SQLite (analytics database) using Flask and SQLAlchemy.

## Setup Instructions

### Prerequisites

- Python 3.8+
- MySQL 5.7+ with Sakila database installed
- SQLite 3

### Installation Steps

1. **Navigate to project directory**

   ```bash
   cd db_assignment4
   ```

2. **Create and activate virtual environment**

   ```bash
   python -m venv venv
   source venv/bin/activate
   ```

3. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**

   Create a `.env` file in the project root:

   ```bash
   cp .env.example .env
   ```

   Edit `.env` with your configuration (see Environment Variables section below)

5. **Verify Sakila database exists**

   ```bash
   mysql -u root -p -e "SHOW DATABASES LIKE 'sakila';"
   ```

## Environment Variables

Configure the following variables in your `.env` file:

### MySQL Source Database

```env
MYSQL_HOST=localhost          # MySQL server host
MYSQL_PORT=3306              # MySQL server port
MYSQL_USER=root              # MySQL username
MYSQL_PASSWORD=your_password # MySQL password
MYSQL_DATABASE=sakila        # Source database name
```

### SQLite Target Database

```env
SQLITE_PATH=analytics.db     # Path to SQLite database file
```

### Sync Configuration

```env
VALIDATION_DAYS=30           # Days to look back for validation checks
BATCH_SIZE=1000             # Number of records to process per batch
```

### Logging

```env
LOG_LEVEL=INFO              # Logging level (DEBUG, INFO, WARNING, ERROR)
```

## CLI Commands

### 1. Initialize Database (`flask init`)

Creates the analytics database with all required tables.

**Command:**

```bash
flask init
```

**What it does:**

- Verifies MySQL connection to Sakila database
- Creates SQLite database file
- Creates all dimension tables (film, actor, category, store, customer)
- Creates bridge tables (film-actor, film-category)
- Creates fact tables (rental, payment)
- Populates date dimension (2005-2027)
- Creates sync_state tracking table

---

### 2. Full Load (`flask full-load`)

Loads all data from MySQL Sakila to SQLite analytics database.

**Command:**

```bash
flask full-load
```

**What it does:**

- Loads all dimension records from Sakila
- Loads bridge table relationships
- Loads fact table transactions
- Updates sync_state timestamps

**Process Order:**

1. Dimensions (film, actor, category, store, customer)
2. Bridges (film-actor, film-category relationships)
3. Facts (rentals, payments)

---

### 3. Incremental Sync (`flask incremental`)

Syncs only new or changed records since last sync.

**Command:**

```bash
flask incremental
```

**What it does:**

- Reads last sync timestamps from sync_state table
- Queries only records modified after last sync
- Updates existing dimension records (Type 1 SCD - overwrites)
- Inserts new fact records
- Updates sync_state with new timestamps

**When to use:** Run periodically (hourly/daily) to keep analytics database current

---

### 4. Validate (`flask validate`)

Validates data consistency between MySQL and SQLite.

**Command:**

```bash
flask validate              # Validates last 30 days (default)
flask validate --days 7     # Validates last 7 days
```

**What it checks:**

- Total customer counts match
- Rental counts match (for specified time period)
- Payment counts match (for specified time period)
- Payment totals by store match

## Schema Diagrams

### Target Database (SQLite Analytics)

```mermaid
erDiagram
    FACT_RENTAL }o--|| DIM_DATE : "rental date"
    FACT_RENTAL }o--|| DIM_DATE : "return date"
    FACT_RENTAL }o--|| DIM_FILM : film
    FACT_RENTAL }o--|| DIM_STORE : store
    FACT_RENTAL }o--|| DIM_CUSTOMER : customer
    
    FACT_PAYMENT }o--|| DIM_DATE : "payment date"
    FACT_PAYMENT }o--|| DIM_CUSTOMER : customer
    FACT_PAYMENT }o--|| DIM_STORE : store
    
    BRIDGE_FILM_ACTOR }o--|| DIM_FILM : film
    BRIDGE_FILM_ACTOR }o--|| DIM_ACTOR : actor
    
    BRIDGE_FILM_CATEGORY }o--|| DIM_FILM : film
    BRIDGE_FILM_CATEGORY }o--|| DIM_CATEGORY : category
    
    DIM_DATE {
        int date_key PK "YYYYMMDD"
        date date UK
        int year
        int quarter
        int month
        int day_of_month
        int day_of_week
        int is_weekend
    }
    
    DIM_FILM {
        int film_key PK "surrogate"
        int film_id UK "natural key"
        string title
        string rating
        int length
        string language
        int release_year
        timestamp last_update
    }
    
    DIM_ACTOR {
        int actor_key PK "surrogate"
        int actor_id UK "natural key"
        string first_name
        string last_name
        timestamp last_update
    }
    
    DIM_CATEGORY {
        int category_key PK "surrogate"
        int category_id UK "natural key"
        string name
        timestamp last_update
    }
    
    DIM_STORE {
        int store_key PK "surrogate"
        int store_id UK "natural key"
        string city
        string country
        timestamp last_update
    }
    
    DIM_CUSTOMER {
        int customer_key PK "surrogate"
        int customer_id UK "natural key"
        string first_name
        string last_name
        int active
        string city
        string country
        timestamp last_update
    }
    
    BRIDGE_FILM_ACTOR {
        int film_key PK_FK
        int actor_key PK_FK
    }
    
    BRIDGE_FILM_CATEGORY {
        int film_key PK_FK
        int category_key PK_FK
    }
    
    FACT_RENTAL {
        int fact_rental_key PK
        int rental_id UK "natural key"
        int date_key_rented FK
        int date_key_returned FK
        int film_key FK
        int store_key FK
        int customer_key FK
        int staff_id
        int rental_duration_days
    }
    
    FACT_PAYMENT {
        int fact_payment_key PK
        int payment_id UK "natural key"
        int date_key_paid FK
        int customer_key FK
        int store_key FK
        int staff_id
        decimal amount
    }
    
    SYNC_STATE {
        string table_name PK
        timestamp last_synced_at
        int records_synced
        string last_sync_status
    }
```
