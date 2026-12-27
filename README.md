# Flight Management Database

A MySQL database for a flight booking system. A user creates a trip, then books flights, seats and meals for that trip, all in one database.

Built as a team project for AISE 3309 (Database Management Systems) at Western University.

## What it does

- **Trips:** each customer can create named trips that group their bookings together.
- **Flights:** domestic and international flights between airports, including connecting flights.
- **Seats:** seat selection for each flight on a booking.
- **Meals:** meal requests using standard airline meal codes (e.g. `VGML` for vegetarian).
- **Loyalty members:** customers can also be loyalty program members.

## Database design

<!-- Add your ER diagram image here, e.g.: ![ER diagram](docs/er-diagram.png) -->

| Table | Key | Notes |
|---|---|---|
| Consumer | email | Customer account; Loyalty Member is a subtype |
| Trip | consumer email + trip name | A customer's trip; holds its bookings |
| Booking | booking reference | A booking that belongs to a trip |
| Flight | flight number + departure date | Domestic or international; can link to connecting flights |
| Airport | IATA code | e.g. `YYZ`, `YXU` |
| Seat | flight number + departure date + seat number | Weak entity; depends on its flight |
| Meal | IATA meal code | Meals a flight offers |

## Getting started

### Requirements
- MySQL 8.0 or later

### Setup
1. Clone the repository:
   ```bash
   git clone https://github.com/RaidMiyata/flight-management-database.git
   cd flight-management-database
   ```
2. Copy the example environment file and fill in your MySQL credentials:
   ```bash
   cp .env.example .env
   ```
   Never commit your `.env` file. It is listed in `.gitignore`.
3. Create the database and tables:
   ```bash
   mysql -u <your_user> -p < schema.sql
   ```
4. (Optional) Load the sample data:
   ```bash
   mysql -u <your_user> -p < sample_data.sql
   ```

<!-- Change schema.sql / sample_data.sql to your real file names. -->

## Project structure

<!-- Update to match your files -->
```
flight-management-database/
├── schema.sql        # Creates the database and tables
├── sample_data.sql   # Sample records for testing
├── .env.example      # Template for MySQL credentials
└── README.md
```

## Team

Built by Group 8 for AISE 3309 at Western University.
Raiden Miyata: <!-- your part, e.g. ER design, schema, queries -->
