# LifeSaver - Blood Donation Platform

A full-stack Django web app that connects people who need blood with eligible donors, with a privacy-first contact flow.

## Features
- Register, login, logout
- Donor profile: name, gender, age, blood group, city, availability
- Find Donors: all eligible donors with pagination, filter by blood group and city
- Blood Requests: public board with requester name, patient age and gender, blood group, units and urgency
- My Network with three tabs: **Received**, **Sent** and **Connected**
- Mutual accept flow: contact numbers are shown only in the Connected tab, after the other person accepts
- Direct request to a donor, or "I can help" on a public request. Both need an accept. Pending requests expire in 48 hours
- Rules: 90-day gap between donations, donor age 18 to 65, one pending request per donor, daily request limit, maximum 3 open requests per user
- REST API with Django REST Framework, token authentication and filters. Phone numbers are hidden from other users
- Django admin panel

## Tech stack
Python, Django, Django REST Framework, PostgreSQL, Bootstrap, PyTest, GitHub Actions

## Run locally
```bash
git clone https://github.com/gaikwadshubham994/lifesaver.git
cd lifesaver
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file in the project root:
```
DB_NAME=lifesaver_db
DB_USER=postgres
DB_PASSWORD=your_password
DB_HOST=localhost
DB_PORT=5432
```

Create the `lifesaver_db` database in PostgreSQL, then:
```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```
Open http://127.0.0.1:8000

## Tests
```bash
pytest
```
28 tests cover the APIs, the privacy rules, the accept flow and validation. They also run on every push with GitHub Actions.

## API
- `POST /api/auth/register/` and `POST /api/auth/login/`
- `GET /api/donors/?blood_group=O%2B&city=pune`
- `GET` and `PUT /api/donors/me/`
- `GET` and `POST /api/requests/`
- `PATCH /api/requests/{id}/close/`

## Privacy design
- Phone numbers are never shown in search results, on the Blood Requests board, or in the API for other users
- A number is shown only in the Connected tab, after the other person accepts, and stays visible for 7 days
- Only the person who received a request can accept or decline it
- Messages cannot contain phone numbers