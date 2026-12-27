-- Assignment 3 - Task 4
-- Author: Nora
-- Flight Booking Database
-- Seven SELECT Queries

-- Query 1: List all airports
SELECT iataCode, airportName, city, country
FROM Airport
ORDER BY country, city, iataCode;

-- Query 2: Search flights by time and budget
SELECT f.flightNum, r.airline,
       r.departureCode, r.arrivalCode,
       f.departureDate, r.departureTime,
       f.arrivalDate, r.arrivalTime,
       f.status, fa.cabinClass,
       fa.baseFare + fa.taxesFees AS totalFare,
       fa.currency
FROM Route r
JOIN Flight f
    ON r.flightNum = f.flightNum
JOIN Fare fa
    ON f.flightNum = fa.flightNum
    AND f.departureDate = fa.departureDate
WHERE r.departureCode = 'YYZ'
    AND r.arrivalCode = 'YXU'
    AND f.departureDate = DATE '2026-12-12'
    AND r.departureTime BETWEEN TIME '12:00:00'
                            AND TIME '18:00:00'
    AND f.status IN ('Scheduled', 'Delayed', 'Boarding')
    AND fa.currency = 'CAD'
    AND fa.baseFare + fa.taxesFees <= 500
ORDER BY totalFare, r.departureTime,
         f.flightNum, fa.cabinClass;
         
         -- Query 3: Find available seats on a flight
SELECT s.flightNum, s.departureDate,
       s.seatNum, s.cabinClass, s.seatType
FROM Seat s
JOIN Flight f ON s.flightNum = f.flightNum
    AND s.departureDate = f.departureDate
WHERE f.status IN ('Scheduled', 'Delayed', 'Boarding')
    AND s.flightNum = 'AC1081'
    AND s.departureDate = DATE '2026-12-12'
    AND NOT EXISTS (
        SELECT 1
        FROM Booking b
        WHERE b.flightNum = s.flightNum
            AND b.departureDate = s.departureDate
            AND b.seatNum = s.seatNum
            AND b.status <> 'Cancelled'
    )
ORDER BY s.departureDate, s.flightNum, s.seatNum;

-- Query 4: Calculate total trip cost
SELECT t.email, t.tripName,
       COUNT(b.bookingRefNum) AS activeBookings,
       COALESCE(SUM(b.pricePaid + COALESCE(m.price, 0)), 0)
           AS totalCost
FROM Trip t
LEFT JOIN Booking b
    ON t.email = b.email
    AND t.tripName = b.tripName
    AND b.status <> 'Cancelled'
LEFT JOIN Meal m
    ON b.mealCode = m.mealCode
WHERE t.email = 'aisha.adams454@outlook.com'
    AND t.tripName = 'Calgary Holiday'
GROUP BY t.email, t.tripName
ORDER BY t.email, t.tripName;

-- Query 5: Display a trip itinerary
SELECT b.email, b.tripName, b.bookingRefNum,
       f.flightNum, r.departureCode, r.arrivalCode,
       f.departureDate, r.departureTime,
       f.arrivalDate, r.arrivalTime, b.seatNum,
       b.status AS bookingStatus,
       f.status AS flightStatus
FROM Booking b
JOIN Trip t ON b.email = t.email
    AND b.tripName = t.tripName
JOIN Flight f ON b.flightNum = f.flightNum
    AND b.departureDate = f.departureDate
JOIN Route r ON f.flightNum = r.flightNum
WHERE b.status <> 'Cancelled'
    AND t.email = 'aisha.adams454@outlook.com'
    AND t.tripName = 'Calgary Holiday'
ORDER BY b.email, b.tripName, f.departureDate,
         r.departureTime, f.flightNum;
         
         -- Query 6: Find flights offering vegan meals
SELECT f.flightNum, f.departureDate,
       r.departureCode, r.arrivalCode
FROM Flight f
JOIN Route r ON f.flightNum = r.flightNum
WHERE f.status IN ('Scheduled', 'Delayed', 'Boarding')
    AND EXISTS (
        SELECT 1
        FROM FlightMeal fm
        WHERE fm.flightNum = f.flightNum
            AND fm.departureDate = f.departureDate
            AND fm.mealCode = 'VGML'
    )
ORDER BY f.departureDate, f.flightNum;

-- Query 7: Find the cheapest fare for each flight
SELECT fa.flightNum, fa.departureDate,
       r.departureCode, r.arrivalCode,
       fa.cabinClass,
       fa.baseFare + fa.taxesFees AS totalFare,
       fa.currency
FROM Fare fa
JOIN Route r ON fa.flightNum = r.flightNum
WHERE fa.baseFare + fa.taxesFees = (
    SELECT MIN(fa2.baseFare + fa2.taxesFees)
    FROM Fare fa2
    WHERE fa2.flightNum = fa.flightNum
        AND fa2.departureDate = fa.departureDate
        AND fa2.currency = fa.currency
)
ORDER BY fa.departureDate, fa.flightNum;