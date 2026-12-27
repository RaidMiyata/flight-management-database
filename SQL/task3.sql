-- =====================================================================
-- AISE 3309 · Group 8 · Assignment 3 · Task 1: SQL database schema
-- Flight Booking Management System
--
-- Built from the final A2 relational schema after normalization, with
-- these decisions (see the report's "Final schema" section):
--   * Route split out of Flight (flightNum -> airline, airports, times).
--   * DomesticFlight dropped; InternationalFlight kept for customsInfo.
--     Domestic vs international is derived from the two airports' countries.
--   * destinationCountry dropped (derivable via Route.arrivalCode -> Airport.country).
--   * Booking.mealCode is NOT NULL: every flight offers a standard meal (flaw 12).
--   * Names follow the A2 Task 2 schema (bookingRefNum, postalCode,
--     airportName, timezone).
--   * Derived attributes (age, duration, totalFare, totalCost,
--     isAvailable, flightType) are not stored; they are computed in queries.
-- =====================================================================

DROP DATABASE IF EXISTS flight_booking;
CREATE DATABASE flight_booking;
USE flight_booking;

-- ---------------------------------------------------------------------
-- Consumers
-- ---------------------------------------------------------------------
CREATE TABLE Consumer (
    email          VARCHAR(255) NOT NULL,
    password       VARCHAR(255) NOT NULL,
    fName          VARCHAR(50)  NOT NULL,
    lName          VARCHAR(50)  NOT NULL,
    dateOfBirth    DATE         NOT NULL,
    street         VARCHAR(100),
    city           VARCHAR(60),
    stateProvince  VARCHAR(60),
    postalCode     VARCHAR(12),
    country        VARCHAR(60),
    CONSTRAINT pk_consumer PRIMARY KEY (email)
);

CREATE TABLE ConsumerPhone (
    email    VARCHAR(255) NOT NULL,
    phoneNo  VARCHAR(20)  NOT NULL,
    CONSTRAINT pk_consumerphone PRIMARY KEY (email, phoneNo),
    CONSTRAINT fk_phone_consumer FOREIGN KEY (email)
        REFERENCES Consumer (email)
        ON DELETE CASCADE ON UPDATE CASCADE
);

CREATE TABLE LoyaltyMember (
    email          VARCHAR(255) NOT NULL,
    membershipNo   VARCHAR(12)  NOT NULL,
    tier           VARCHAR(10)  NOT NULL DEFAULT 'Bronze',
    pointsBalance  INT          NOT NULL DEFAULT 0,
    CONSTRAINT pk_loyalty PRIMARY KEY (email),
    CONSTRAINT ak_loyalty_membershipno UNIQUE (membershipNo),
    CONSTRAINT fk_loyalty_consumer FOREIGN KEY (email)
        REFERENCES Consumer (email)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT chk_loyalty_tier CHECK (tier IN ('Bronze', 'Silver', 'Gold', 'Platinum')),
    CONSTRAINT chk_loyalty_points CHECK (pointsBalance >= 0)
);

-- ---------------------------------------------------------------------
-- Airports
-- ---------------------------------------------------------------------
CREATE TABLE Airport (
    iataCode     CHAR(3)      NOT NULL,
    icaoCode     CHAR(4)      NOT NULL,
    airportName  VARCHAR(100) NOT NULL,
    city         VARCHAR(60)  NOT NULL,
    country      VARCHAR(60)  NOT NULL,
    timezone     VARCHAR(40)  NOT NULL,   -- IANA name, e.g. 'America/Toronto'
    CONSTRAINT pk_airport PRIMARY KEY (iataCode),
    CONSTRAINT ak_airport_icao UNIQUE (icaoCode)
);

CREATE TABLE AirportTerminal (
    iataCode  CHAR(3)     NOT NULL,
    terminal  VARCHAR(10) NOT NULL,
    CONSTRAINT pk_airportterminal PRIMARY KEY (iataCode, terminal),
    CONSTRAINT fk_terminal_airport FOREIGN KEY (iataCode)
        REFERENCES Airport (iataCode)
        ON DELETE CASCADE ON UPDATE CASCADE
);

-- ---------------------------------------------------------------------
-- Trips (weak entity of Consumer)
-- ---------------------------------------------------------------------
CREATE TABLE Trip (
    email        VARCHAR(255) NOT NULL,
    tripName     VARCHAR(100) NOT NULL,
    destination  VARCHAR(100),
    startDate    DATE,
    endDate      DATE,
    CONSTRAINT pk_trip PRIMARY KEY (email, tripName),
    CONSTRAINT fk_trip_consumer FOREIGN KEY (email)
        REFERENCES Consumer (email)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT chk_trip_dates CHECK (endDate IS NULL OR startDate IS NULL OR endDate >= startDate)
);

-- ---------------------------------------------------------------------
-- Routes and dated flights (Flight decomposed in A2 to reach 2NF)
-- ---------------------------------------------------------------------
CREATE TABLE Route (
    flightNum      VARCHAR(8)   NOT NULL,   -- e.g. 'AC101'
    airline        VARCHAR(60)  NOT NULL,
    departureCode  CHAR(3)      NOT NULL,
    arrivalCode    CHAR(3)      NOT NULL,
    departureTime  TIME         NOT NULL,   -- local time at departure airport
    arrivalTime    TIME         NOT NULL,   -- local time at arrival airport
    CONSTRAINT pk_route PRIMARY KEY (flightNum),
    CONSTRAINT fk_route_departure FOREIGN KEY (departureCode)
        REFERENCES Airport (iataCode)
        ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT fk_route_arrival FOREIGN KEY (arrivalCode)
        REFERENCES Airport (iataCode)
        ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT chk_route_airports CHECK (departureCode <> arrivalCode)
);

CREATE TABLE Flight (
    flightNum          VARCHAR(8)  NOT NULL,
    departureDate      DATE        NOT NULL,
    arrivalDate        DATE        NOT NULL,
    status             VARCHAR(12) NOT NULL DEFAULT 'Scheduled',
    departureGate      VARCHAR(6),
    departureTerminal  VARCHAR(10),
    arrivalGate        VARCHAR(6),
    arrivalTerminal    VARCHAR(10),
    CONSTRAINT pk_flight PRIMARY KEY (flightNum, departureDate),
    CONSTRAINT fk_flight_route FOREIGN KEY (flightNum)
        REFERENCES Route (flightNum)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT chk_flight_dates CHECK (arrivalDate >= departureDate),
    CONSTRAINT chk_flight_status CHECK (status IN ('Scheduled', 'Boarding', 'Departed', 'Arrived', 'Delayed', 'Cancelled'))
);

-- Speeds up "flights on a date" searches (the PK index starts with flightNum).
CREATE INDEX idx_flight_date ON Flight (departureDate);

-- Subclass kept only for its own attribute (customsInfo).
CREATE TABLE InternationalFlight (
    flightNum      VARCHAR(8)   NOT NULL,
    departureDate  DATE         NOT NULL,
    customsInfo    VARCHAR(255) NOT NULL,
    CONSTRAINT pk_internationalflight PRIMARY KEY (flightNum, departureDate),
    CONSTRAINT fk_intl_flight FOREIGN KEY (flightNum, departureDate)
        REFERENCES Flight (flightNum, departureDate)
        ON DELETE CASCADE ON UPDATE CASCADE
);

CREATE TABLE Fare (
    flightNum      VARCHAR(8)    NOT NULL,
    departureDate  DATE          NOT NULL,
    cabinClass     VARCHAR(16)   NOT NULL,
    baseFare       DECIMAL(10,2) NOT NULL,
    taxesFees      DECIMAL(10,2) NOT NULL DEFAULT 0,
    currency       CHAR(3)       NOT NULL DEFAULT 'CAD',
    CONSTRAINT pk_fare PRIMARY KEY (flightNum, departureDate, cabinClass),
    CONSTRAINT fk_fare_flight FOREIGN KEY (flightNum, departureDate)
        REFERENCES Flight (flightNum, departureDate)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT chk_fare_cabin CHECK (cabinClass IN ('Economy', 'Premium Economy', 'Business', 'First')),
    CONSTRAINT chk_fare_amounts CHECK (baseFare >= 0 AND taxesFees >= 0)
);

-- Recursive M:N ConnectsTo (layovers).
-- Its foreign keys use RESTRICT because MySQL does not allow CHECK constraints
-- on foreign-key columns that have a CASCADE action (same for Route's airports).
CREATE TABLE FlightConnection (
    flightNum          VARCHAR(8) NOT NULL,
    departureDate      DATE       NOT NULL,
    nextFlightNum      VARCHAR(8) NOT NULL,
    nextDepartureDate  DATE       NOT NULL,
    CONSTRAINT pk_flightconnection PRIMARY KEY (flightNum, departureDate, nextFlightNum, nextDepartureDate),
    CONSTRAINT fk_conn_from FOREIGN KEY (flightNum, departureDate)
        REFERENCES Flight (flightNum, departureDate)
        ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT fk_conn_to FOREIGN KEY (nextFlightNum, nextDepartureDate)
        REFERENCES Flight (flightNum, departureDate)
        ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT chk_conn_not_self CHECK (flightNum <> nextFlightNum OR departureDate <> nextDepartureDate),
    CONSTRAINT chk_conn_order CHECK (nextDepartureDate >= departureDate)
);

-- Weak entity Seat, identified through Flight
CREATE TABLE Seat (
    flightNum      VARCHAR(8)  NOT NULL,
    departureDate  DATE        NOT NULL,
    seatNum        VARCHAR(4)  NOT NULL,   -- e.g. '12A'
    cabinClass     VARCHAR(16) NOT NULL,
    seatType       VARCHAR(8)  NOT NULL,
    CONSTRAINT pk_seat PRIMARY KEY (flightNum, departureDate, seatNum),
    CONSTRAINT fk_seat_flight FOREIGN KEY (flightNum, departureDate)
        REFERENCES Flight (flightNum, departureDate)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT chk_seat_cabin CHECK (cabinClass IN ('Economy', 'Premium Economy', 'Business', 'First')),
    CONSTRAINT chk_seat_type CHECK (seatType IN ('Window', 'Middle', 'Aisle'))
);

-- ---------------------------------------------------------------------
-- Meals
-- ---------------------------------------------------------------------
CREATE TABLE Meal (
    mealCode         CHAR(4)      NOT NULL,   -- IATA special meal code, e.g. 'VGML'; 'STML' = standard
    description      VARCHAR(100) NOT NULL,
    dietaryCategory  VARCHAR(30)  NOT NULL,
    price            DECIMAL(6,2) NOT NULL DEFAULT 0,
    CONSTRAINT pk_meal PRIMARY KEY (mealCode),
    CONSTRAINT chk_meal_price CHECK (price >= 0)
);

CREATE TABLE FlightMeal (
    flightNum      VARCHAR(8) NOT NULL,
    departureDate  DATE       NOT NULL,
    mealCode       CHAR(4)    NOT NULL,
    CONSTRAINT pk_flightmeal PRIMARY KEY (flightNum, departureDate, mealCode),
    CONSTRAINT fk_fm_flight FOREIGN KEY (flightNum, departureDate)
        REFERENCES Flight (flightNum, departureDate)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_fm_meal FOREIGN KEY (mealCode)
        REFERENCES Meal (mealCode)
        ON DELETE RESTRICT ON UPDATE CASCADE
);

-- ---------------------------------------------------------------------
-- Bookings (composition: a booking cannot exist without its trip)
-- ---------------------------------------------------------------------
CREATE TABLE Booking (
    bookingRefNum  CHAR(6)       NOT NULL,   -- e.g. 'K7Q2XM'
    bookingDate    DATE          NOT NULL,
    status         VARCHAR(10)   NOT NULL DEFAULT 'Confirmed',
    pricePaid      DECIMAL(10,2) NOT NULL,
    email          VARCHAR(255)  NOT NULL,
    tripName       VARCHAR(100)  NOT NULL,
    flightNum      VARCHAR(8)    NOT NULL,
    departureDate  DATE          NOT NULL,
    seatNum        VARCHAR(4),               -- optional: seat selection is optional
    mealCode       CHAR(4)       NOT NULL,   -- standard meal if none chosen
    CONSTRAINT pk_booking PRIMARY KEY (bookingRefNum),
    CONSTRAINT fk_booking_trip FOREIGN KEY (email, tripName)
        REFERENCES Trip (email, tripName)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_booking_flight FOREIGN KEY (flightNum, departureDate)
        REFERENCES Flight (flightNum, departureDate)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    -- A NULL seatNum skips this check (MATCH SIMPLE), so unseated bookings are allowed.
    CONSTRAINT fk_booking_seat FOREIGN KEY (flightNum, departureDate, seatNum)
        REFERENCES Seat (flightNum, departureDate, seatNum)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    -- The meal must be one offered on this booking's flight.
    CONSTRAINT fk_booking_flightmeal FOREIGN KEY (flightNum, departureDate, mealCode)
        REFERENCES FlightMeal (flightNum, departureDate, mealCode)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT chk_booking_status CHECK (status IN ('Pending', 'Confirmed', 'Cancelled')),
    CONSTRAINT chk_booking_price CHECK (pricePaid >= 0)
);

CREATE INDEX idx_booking_status ON Booking (status);

-- ---------------------------------------------------------------------
-- Trigger: a seat can be held by at most one active (not cancelled) booking.
-- A UNIQUE constraint cannot express this because cancelled bookings stay
-- in the table and may share a seat with a newer active booking.
-- (DELIMITER is a MySQL client command, needed only to define the triggers.)
-- ---------------------------------------------------------------------
DELIMITER //

CREATE TRIGGER trg_booking_seat_insert
BEFORE INSERT ON Booking
FOR EACH ROW
BEGIN
    IF NEW.seatNum IS NOT NULL AND NEW.status <> 'Cancelled' AND EXISTS (
        SELECT 1 FROM Booking b
        WHERE b.flightNum = NEW.flightNum
          AND b.departureDate = NEW.departureDate
          AND b.seatNum = NEW.seatNum
          AND b.status <> 'Cancelled'
    ) THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Seat already has an active booking on this flight';
    END IF;
END//

CREATE TRIGGER trg_booking_seat_update
BEFORE UPDATE ON Booking
FOR EACH ROW
BEGIN
    IF NEW.seatNum IS NOT NULL AND NEW.status <> 'Cancelled' AND EXISTS (
        SELECT 1 FROM Booking b
        WHERE b.flightNum = NEW.flightNum
          AND b.departureDate = NEW.departureDate
          AND b.seatNum = NEW.seatNum
          AND b.status <> 'Cancelled'
          AND b.bookingRefNum <> OLD.bookingRefNum
    ) THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Seat already has an active booking on this flight';
    END IF;
END//

DELIMITER ;

-- ---------------------------------------------------------------------
-- For the report: show each relation's structure (screenshot these).
-- ---------------------------------------------------------------------
DESCRIBE Consumer;
DESCRIBE ConsumerPhone;
DESCRIBE LoyaltyMember;
DESCRIBE Airport;
DESCRIBE AirportTerminal;
DESCRIBE Trip;
DESCRIBE Route;
DESCRIBE Flight;
DESCRIBE InternationalFlight;
DESCRIBE Fare;
DESCRIBE FlightConnection;
DESCRIBE Seat;
DESCRIBE Meal;
DESCRIBE FlightMeal;
DESCRIBE Booking;