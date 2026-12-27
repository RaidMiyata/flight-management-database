-- =====================================================================
-- AISE 3309 · Group 8 · Assignment 3 · Task 5: Data modification commands
-- Flight Booking Management System
--
-- Run AFTER the full data load and AFTER the DUMP export (these commands
-- change data). In Workbench, turn off Safe Updates first
-- (Edit > Preferences > SQL Editor), or run: SET SQL_SAFE_UPDATES = 0;
-- Each command has a "before" query, the command, and an "after" query.
-- =====================================================================

USE flight_booking;

-- ---------------------------------------------------------------------
-- 5.1 UPDATE several tuples at once, using a correlated EXISTS subquery.
-- When the airline cancels a flight, every booking on that flight that is
-- still active (Pending or Confirmed) is cancelled.
-- ---------------------------------------------------------------------

-- Before: active bookings that sit on a cancelled flight
SELECT b.bookingRefNum, b.flightNum, b.departureDate, b.status AS bookingStatus, f.status AS flightStatus
FROM Booking b
JOIN Flight f ON f.flightNum = b.flightNum AND f.departureDate = b.departureDate
WHERE f.status = 'Cancelled' AND b.status <> 'Cancelled';

UPDATE Booking
SET status = 'Cancelled'
WHERE status <> 'Cancelled'
  AND EXISTS (SELECT *
              FROM Flight f
              WHERE f.flightNum = Booking.flightNum
                AND f.departureDate = Booking.departureDate
                AND f.status = 'Cancelled');

-- After: should return no rows
SELECT b.bookingRefNum, b.flightNum, b.departureDate, b.status AS bookingStatus, f.status AS flightStatus
FROM Booking b
JOIN Flight f ON f.flightNum = b.flightNum AND f.departureDate = b.departureDate
WHERE f.status = 'Cancelled' AND b.status <> 'Cancelled';

-- ---------------------------------------------------------------------
-- 5.2 INSERT the result of a query.
-- Offer the vegan meal (VGML) on every international flight that is not
-- cancelled and does not already offer it. "International" is derived from
-- the countries of the route's two airports.
-- ---------------------------------------------------------------------

-- Before
SELECT COUNT(*) AS vgmlOffers FROM FlightMeal WHERE mealCode = 'VGML';

INSERT INTO FlightMeal (flightNum, departureDate, mealCode)
SELECT f.flightNum, f.departureDate, 'VGML'
FROM Flight f
JOIN Route r     ON r.flightNum = f.flightNum
JOIN Airport dep ON dep.iataCode = r.departureCode
JOIN Airport arr ON arr.iataCode = r.arrivalCode
WHERE dep.country <> arr.country
  AND f.status <> 'Cancelled'
  AND NOT EXISTS (SELECT *
                  FROM FlightMeal fm
                  WHERE fm.flightNum = f.flightNum
                    AND fm.departureDate = f.departureDate
                    AND fm.mealCode = 'VGML');

-- After
SELECT COUNT(*) AS vgmlOffers FROM FlightMeal WHERE mealCode = 'VGML';

-- ---------------------------------------------------------------------
-- 5.3 DELETE a specific set of tuples.
-- Remove trips that have already ended and never had a booking.
-- Booking references Trip with ON DELETE CASCADE, so without the NOT EXISTS
-- guard this would also silently delete the bookings of past trips.
-- ---------------------------------------------------------------------

-- Before: the trips that will be deleted
SELECT t.email, t.tripName, t.endDate
FROM Trip t
WHERE t.endDate < CURRENT_DATE
  AND NOT EXISTS (SELECT * FROM Booking b
                  WHERE b.email = t.email AND b.tripName = t.tripName);

DELETE FROM Trip
WHERE endDate < CURRENT_DATE
  AND NOT EXISTS (SELECT *
                  FROM Booking b
                  WHERE b.email = Trip.email
                    AND b.tripName = Trip.tripName);

-- After: should return no rows
SELECT t.email, t.tripName, t.endDate
FROM Trip t
WHERE t.endDate < CURRENT_DATE
  AND NOT EXISTS (SELECT * FROM Booking b
                  WHERE b.email = t.email AND b.tripName = t.tripName);
