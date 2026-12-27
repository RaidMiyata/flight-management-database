-- =====================================================================
-- AISE 3309 · Group 8 · Assignment 3 · Task 6: Views
-- Flight Booking Management System
--
-- Some statements below are EXPECTED TO FAIL (marked "Expected: ERROR").
-- In Workbench, run those one at a time (Ctrl+Enter on the statement) and
-- screenshot the error in the Output panel; a full-script run stops at the
-- first error.
-- =====================================================================

USE flight_booking;

DROP VIEW IF EXISTS FlightWithType;
DROP VIEW IF EXISTS ActiveBooking;

-- =====================================================================
-- View 1: FlightWithType
-- Every dated flight with its route and the derived attribute flightType
-- (Domestic when both airports are in the same country).
-- =====================================================================
CREATE VIEW FlightWithType AS
SELECT f.flightNum, f.departureDate, r.airline, r.departureCode, r.arrivalCode, f.status,
       CASE WHEN dep.country = arr.country THEN 'Domestic'
            ELSE 'International' END AS flightType
FROM Flight f
JOIN Route r     ON r.flightNum = f.flightNum
JOIN Airport dep ON dep.iataCode = r.departureCode
JOIN Airport arr ON arr.iataCode = r.arrivalCode;

-- Queries on the view
SELECT flightType, COUNT(*) AS numFlights
FROM FlightWithType
GROUP BY flightType;

SELECT flightNum, departureDate, departureCode, arrivalCode, status
FROM FlightWithType
WHERE flightType = 'International' AND status <> 'Cancelled'
ORDER BY departureDate, flightNum;

-- Modification attempts
-- (a) Insert a full row. Expected: ERROR 1394 (join view needs a column list)
INSERT INTO FlightWithType
VALUES ('AC200', '2026-12-12', 'Air Canada', 'YYZ', 'YVR', 'Scheduled', 'Domestic');

-- (b) Insert with a column list. Expected: ERROR 1471 (not insertable-into)
INSERT INTO FlightWithType (flightNum, departureDate, status)
VALUES ('AC101', '2026-12-12', 'Scheduled');

-- (c) Update the derived column. Expected: ERROR 1348 (column not updatable)
UPDATE FlightWithType SET flightType = 'Domestic' WHERE flightNum = 'AC848';

-- (d) Update columns from two base tables. Expected: ERROR 1393
UPDATE FlightWithType SET status = 'Delayed', departureCode = 'YVR'
WHERE flightNum = 'AC101' AND departureDate = '2026-12-10';

-- (e) Delete through the join. Expected: ERROR 1395
DELETE FROM FlightWithType WHERE flightNum = 'AC101' AND departureDate = '2026-12-10';

-- (f) Update one plain column of one base table. MySQL ALLOWS this (1 row affected),
--     even though the view is not updatable under the ISO rules.
UPDATE FlightWithType SET status = 'Delayed'
WHERE flightNum = 'AC101' AND departureDate = '2026-12-10';

SELECT flightNum, departureDate, status FROM Flight
WHERE flightNum = 'AC101' AND departureDate = '2026-12-10';

-- =====================================================================
-- View 2: ActiveBooking
-- Bookings that are not cancelled. WITH CHECK OPTION rejects any insert or
-- update through the view that would produce a row the view cannot see.
-- =====================================================================
CREATE VIEW ActiveBooking AS
SELECT bookingRefNum, bookingDate, status, pricePaid, email, tripName,
       flightNum, departureDate, seatNum, mealCode
FROM Booking
WHERE status <> 'Cancelled'
WITH CHECK OPTION;

-- Queries on the view
SELECT bookingRefNum, email, tripName, flightNum, departureDate, seatNum, status
FROM ActiveBooking
ORDER BY departureDate, bookingRefNum;

SELECT status, COUNT(*) AS numBookings
FROM ActiveBooking
GROUP BY status;

-- Helper (replace the demo values below with ones from your data):
-- free seats on a flight = seats with no active booking
SELECT s.flightNum, s.departureDate, s.seatNum
FROM Seat s
WHERE s.flightNum = 'AC101' AND s.departureDate = '2026-12-10'
  AND NOT EXISTS (SELECT * FROM ActiveBooking a
                  WHERE a.flightNum = s.flightNum
                    AND a.departureDate = s.departureDate
                    AND a.seatNum = s.seatNum);

-- Modification attempts
-- (a) Insert an active booking through the view. Expected: OK, 1 row affected
INSERT INTO ActiveBooking
VALUES ('MT0001', '2026-11-29', 'Confirmed', 350.00, 'cai@example.com', 'Ski Trip',
        'AC101', '2026-12-10', '4D', 'STML');

SELECT * FROM Booking WHERE bookingRefNum = 'MT0001';

-- (b) Insert a cancelled booking. Expected: ERROR 1369 CHECK OPTION failed
INSERT INTO ActiveBooking
VALUES ('MT0002', '2026-11-29', 'Cancelled', 350.00, 'cai@example.com', 'Ski Trip',
        'AC101', '2026-12-10', '6F', 'STML');

-- (c) Insert onto a seat that already has an active booking.
--     Expected: ERROR 1644 from trigger trg_booking_seat_insert
INSERT INTO ActiveBooking
VALUES ('MT0003', '2026-11-29', 'Confirmed', 350.00, 'cai@example.com', 'Ski Trip',
        'AC101', '2026-12-10', '4D', 'STML');

-- (d) Cancel through the view. Expected: ERROR 1369 CHECK OPTION failed
UPDATE ActiveBooking SET status = 'Cancelled' WHERE bookingRefNum = 'MT0001';

-- (e) Change the seat through the view. Expected: OK, 1 row affected
UPDATE ActiveBooking SET seatNum = '6F' WHERE bookingRefNum = 'MT0001';

SELECT bookingRefNum, seatNum, status FROM Booking WHERE bookingRefNum = 'MT0001';

-- MySQL's updatability flag for both views
SELECT TABLE_NAME, IS_UPDATABLE
FROM information_schema.VIEWS
WHERE TABLE_SCHEMA = 'flight_booking';
