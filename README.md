# OTA (Online Travel Agency) Project

This is a Django-based Online Travel Agency website with Admin and Agent roles, integrated with Sabre GDS.

## Prerequisites

- Python 3.8+
- PostgreSQL
- Sabre GDS Credentials (Bearer Token)

## Setup

1.  **Install Dependencies:**
    ```bash
    pip install -r requirements.txt
    ```
    *(Note: Create a virtual environment first)*

2.  **Environment Variables:**
    Review the `.env` file. It is currently configured to use **SQLite** for easy testing.
    To use **PostgreSQL**, uncomment the Postgres lines and comment out the SQLite lines in `.env`.
    
    You MUST provide your Sabre Bearer Token in `.env`:
    ```
    SABRE_BEARER_TOKEN=your_token_here
    ```

3.  **Database:**
    If using PostgreSQL, ensure the database (default `ota_db`) exists.
    Run migrations:
    ```bash
    python manage.py migrate
    ```

4.  **Create Admin User:**
    ```bash
    python manage.py createsuperuser
    ```

5.  **Run Server:**
    ```bash
    python manage.py runserver
    ```

## Features

- **Roles:**
    - **Admin:** Standard Django Admin interface.
    - **Agent:** Custom dashboard to search and book flights.
- **Flight Search:** Integrated with Sabre `Bargain Finder Max` (BFM).
- **Booking:** Integrated with Sabre `CreatePassengerNameRecordRQ`.
