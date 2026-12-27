-- =====================================================================
-- AISE 3309 · Group 8 · A3 Task 2: INSERT statements (task4.sql)
-- Scenario: the airline opens a new date for route AC1000.
-- Needs: route AC1000 in Route, with at least one earlier dated flight.
-- =====================================================================

USE flight_booking;

-- ---------------------------------------------------------------------
-- 2.1 Single-row INSERT: new dated flight
-- ---------------------------------------------------------------------
INSERT INTO Flight (flightNum, departureDate, arrivalDate, status,
                    departureGate, departureTerminal, arrivalGate, arrivalTerminal)
VALUES ('AC1000', DATE '2027-06-15', DATE '2027-06-15', 'Scheduled',
        'D24', '1', 'C40', 'M');

SELECT * FROM Flight
WHERE flightNum = 'AC1000' AND departureDate = DATE '2027-06-15';

-- ---------------------------------------------------------------------
-- 2.2 Multi-row INSERT: one fare per cabin class
-- ---------------------------------------------------------------------
INSERT INTO Fare (flightNum, departureDate, cabinClass, baseFare, taxesFees, currency)
VALUES ('AC1000', DATE '2027-06-15', 'Economy',          289.00,  71.45, 'CAD'),
       ('AC1000', DATE '2027-06-15', 'Premium Economy',  549.00,  98.10, 'CAD'),
       ('AC1000', DATE '2027-06-15', 'Business',        1249.00, 164.80, 'CAD');

SELECT * FROM Fare
WHERE flightNum = 'AC1000' AND departureDate = DATE '2027-06-15';

-- ---------------------------------------------------------------------
-- 2.3 INSERT ... SELECT: copy the seat map from the route's latest
--     earlier flight (same aircraft layout)
-- ---------------------------------------------------------------------
INSERT INTO Seat (flightNum, departureDate, seatNum, cabinClass, seatType)
SELECT s.flightNum, DATE '2027-06-15', s.seatNum, s.cabinClass, s.seatType
FROM Seat s
WHERE s.flightNum = 'AC1000'
  AND s.departureDate = (SELECT MAX(f.departureDate)
                         FROM Flight f
                         WHERE f.flightNum = 'AC1000'
                           AND f.departureDate < DATE '2027-06-15');

SELECT COUNT(*) AS seatsCopied FROM Seat
WHERE flightNum = 'AC1000' AND departureDate = DATE '2027-06-15';

-- Same pattern for meals, so the new flight can be booked
-- (Booking.mealCode must be offered on the flight).
INSERT INTO FlightMeal (flightNum, departureDate, mealCode)
SELECT fm.flightNum, DATE '2027-06-15', fm.mealCode
FROM FlightMeal fm
WHERE fm.flightNum = 'AC1000'
  AND fm.departureDate = (SELECT MAX(f.departureDate)
                          FROM Flight f
                          WHERE f.flightNum = 'AC1000'
                            AND f.departureDate < DATE '2027-06-15');

SELECT * FROM FlightMeal
WHERE flightNum = 'AC1000' AND departureDate = DATE '2027-06-15';
