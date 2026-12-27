# Flight Management Database

A flight booking system built on MySQL, with a Node.js/Express web app on top. Users create an account and a trip, search flights, book a seat with a meal, and view, change or cancel their bookings.

Built by a team of 5 for AISE 3309 (Database Management Systems) at Western University, Fall 2026.

## Features

| Page | What it does |
|---|---|
| `/accounts` | Create a customer account and a trip |
| `/flights` | Search flights within a budget |
| `/bookings` | Book an open seat and meal on a flight, with protection against double-booking |
| `/trips` | View a trip's itinerary and total cost |
| `/manage` | Change or cancel a booking |
| `/check` | Browse any table to confirm a change worked |

## Database

- **15 tables:** Consumer, ConsumerPhone, LoyaltyMember, Airport, AirportTerminal, Trip, Route, Flight, InternationalFlight, FlightConnection, Fare, Seat, Meal, FlightMeal, Booking
- **About 20,000 rows of realistic test data:** 2,000 customers, 450 flights across 53 airports, 6,300 seats and 3,400 bookings, all made by `SQL/generate_data.py`. The script is seeded, so it always produces the same data. All people in the data are made up.
- **Normalized design:** for example, routes are split out of flights, and derived values such as total fare and flight type are calculated in queries instead of being stored.

## Tech stack

MySQL 8 · Node.js · Express · EJS · mysql2 · Python (data generation)

## Getting started

### Requirements
- MySQL 8.0 or later
- Node.js 18 or later

### 1. Load the database
The dump creates the `flight_booking` database, its tables and all the sample data:
```bash
mysql -u <your_user> -p < Dump/flight_booking_dump.sql
```
(Or open the file in MySQL Workbench and run it.)

### 2. Run the web app
```bash
cd app
npm install
cp .env.example .env    # then add your MySQL username and password to .env
npm start               # or: npm run dev to restart on file changes
```
Open http://localhost:3000. The home page shows whether the database connected.

## Project structure

```
flight-management-database/
├── Dump/
│   └── flight_booking_dump.sql   # Full database: schema + sample data
├── SQL/
│   ├── task3.sql                 # Schema (CREATE TABLE statements)
│   ├── generate_data.py          # Generates the sample data
│   ├── task4.sql                 # INSERT examples
│   ├── task6.sql                 # SELECT queries
│   ├── task7.sql                 # UPDATE / DELETE examples
│   └── task8.sql                 # Views
└── app/
    ├── server.js                 # Express entry point
    ├── db.js                     # MySQL connection pool
    ├── routes/                   # One file per feature
    ├── views/                    # EJS pages
    └── .env.example              # Template for your MySQL credentials
```

## Team

Group 8, AISE 3309, Western University: Raiden Miyata, Nora, Nicole, Michelle, Isabelle

**My part (Raiden):** the seat booking feature (`app/routes/bookings.js`). The booking is added with a single `INSERT ... WHERE NOT EXISTS` statement, so a seat that already has an active booking can't be booked twice. All user input goes through parameterized queries.
