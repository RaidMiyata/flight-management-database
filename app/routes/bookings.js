// Book a seat — owner: Raiden
// Step 1: pick a flight.  Step 2: pick an open seat + meal, enter the trip.
// The INSERT only adds the booking if the seat has no active booking (NOT EXISTS).
const express = require('express');
const db = require('../db');
const { requireFields } = require('../validate');
const router = express.Router();

// All flights, for the step-1 dropdown
async function getFlights() {
  const [rows] = await db.query(
    `SELECT f.flightNum, f.departureDate, r.departureCode, r.arrivalCode, r.departureTime
     FROM Flight f
     JOIN Route r ON r.flightNum = f.flightNum
     WHERE f.status <> 'Cancelled'
     ORDER BY f.departureDate, r.departureTime`
  );
  return rows;
}

// Seats on one flight with no active booking, plus each seat's fare
async function getOpenSeats(flightNum, departureDate) {
  const [rows] = await db.query(
    `SELECT s.seatNum, s.cabinClass, s.seatType,
            fa.baseFare + fa.taxesFees AS totalFare, fa.currency
     FROM Seat s
     JOIN Fare fa ON fa.flightNum     = s.flightNum
                 AND fa.departureDate = s.departureDate
                 AND fa.cabinClass    = s.cabinClass
     WHERE s.flightNum = ? AND s.departureDate = ?
       AND NOT EXISTS (SELECT 1 FROM Booking b
                       WHERE b.flightNum     = s.flightNum
                         AND b.departureDate = s.departureDate
                         AND b.seatNum       = s.seatNum
                         AND b.status <> 'Cancelled')
     ORDER BY s.seatNum`,
    [flightNum, departureDate]
  );
  return rows;
}

// Meals offered on one flight
async function getMeals(flightNum, departureDate) {
  const [rows] = await db.query(
    `SELECT m.mealCode, m.description, m.price
     FROM FlightMeal fm
     JOIN Meal m ON m.mealCode = fm.mealCode
     WHERE fm.flightNum = ? AND fm.departureDate = ?
     ORDER BY m.price, m.mealCode`,
    [flightNum, departureDate]
  );
  return rows;
}

// Random 6-character booking reference, e.g. 'K7Q2XM'
function newBookingRef() {
  const chars = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
  let ref = '';
  for (let i = 0; i < 6; i++) ref += chars[Math.floor(Math.random() * chars.length)];
  return ref;
}

// Render the page with whatever the current step needs
async function renderPage(res, data) {
  const flights = await getFlights();
  let seats = [], meals = [];
  if (data.flightNum && data.departureDate) {
    seats = await getOpenSeats(data.flightNum, data.departureDate);
    meals = await getMeals(data.flightNum, data.departureDate);
  }
  res.render('bookings', { title: 'Book a seat', flights, seats, meals, ...data });
}

// GET /bookings                       -> step 1 (choose flight)
// GET /bookings?flight=AC101|2026-12-19 -> step 2 (open seats + meals)
router.get('/', async (req, res, next) => {
  try {
    const [flightNum, departureDate] = (req.query.flight || '').split('|');
    await renderPage(res, { flightNum, departureDate, form: {} });
  } catch (err) { next(err); }
});

// POST /bookings -> create the booking
router.post('/', async (req, res, next) => {
  const form = req.body;
  const { flightNum, departureDate } = form;

  try {
    // 1. No empty fields
    const missing = requireFields(form, ['email', 'tripName', 'flightNum', 'departureDate', 'seatNum', 'mealCode']);
    if (missing.length) {
      return renderPage(res, { flightNum, departureDate, form, error: 'Please fill in: ' + missing.join(', ') });
    }

    // 2. The trip must exist (clearer message than a foreign-key error)
    const [trips] = await db.query(
      'SELECT 1 FROM Trip WHERE email = ? AND tripName = ?',
      [form.email.trim(), form.tripName.trim()]
    );
    if (trips.length === 0) {
      return renderPage(res, { flightNum, departureDate, form,
        error: `No trip called "${form.tripName}" for ${form.email}. Create the trip first.` });
    }

    // 3. The seat (with a fare) and the meal must exist on this flight
    const [valid] = await db.query(
      `SELECT
         (SELECT COUNT(*) FROM Seat s
          JOIN Fare fa ON fa.flightNum = s.flightNum AND fa.departureDate = s.departureDate
                      AND fa.cabinClass = s.cabinClass
          WHERE s.flightNum = ? AND s.departureDate = ? AND s.seatNum = ?) AS seatOk,
         (SELECT COUNT(*) FROM FlightMeal
          WHERE flightNum = ? AND departureDate = ? AND mealCode = ?) AS mealOk`,
      [flightNum, departureDate, form.seatNum, flightNum, departureDate, form.mealCode]
    );
    if (!valid[0].seatOk || !valid[0].mealOk) {
      return renderPage(res, { flightNum, departureDate, form,
        error: 'That seat or meal is not available on this flight.' });
    }

    // 4. Insert only if the seat is still free (NOT EXISTS).
    //    Price = base fare + taxes for the seat's cabin, plus the meal price.
    const ref = newBookingRef();
    const [result] = await db.query(
      `INSERT INTO Booking (bookingRefNum, bookingDate, status, pricePaid,
                            email, tripName, flightNum, departureDate, seatNum, mealCode)
       SELECT ?, CURRENT_DATE, 'Confirmed', fa.baseFare + fa.taxesFees + m.price,
              ?, ?, s.flightNum, s.departureDate, s.seatNum, m.mealCode
       FROM Seat s
       JOIN Fare fa ON fa.flightNum     = s.flightNum
                   AND fa.departureDate = s.departureDate
                   AND fa.cabinClass    = s.cabinClass
       JOIN Meal m  ON m.mealCode = ?
       WHERE s.flightNum = ? AND s.departureDate = ? AND s.seatNum = ?
         AND NOT EXISTS (SELECT 1 FROM Booking b
                         WHERE b.flightNum     = s.flightNum
                           AND b.departureDate = s.departureDate
                           AND b.seatNum       = s.seatNum
                           AND b.status <> 'Cancelled')`,
      [ref, form.email.trim(), form.tripName.trim(), form.mealCode,
       flightNum, departureDate, form.seatNum]
    );

    // 0 rows inserted = the NOT EXISTS check found an active booking
    if (result.affectedRows === 0) {
      return renderPage(res, { flightNum, departureDate, form,
        error: `Seat ${form.seatNum} is already booked on ${flightNum} (${departureDate}). Pick another seat.` });
    }

    renderPage(res, { flightNum, departureDate, form: {}, bookedRef: ref,
      success: `Booked! Reference ${ref}: seat ${form.seatNum} on ${flightNum}, ${departureDate}.` });

  } catch (err) {
    // Safety nets from the database itself
    if (err.sqlState === '45000') {             // seat trigger
      return renderPage(res, { flightNum, departureDate, form, error: err.sqlMessage });
    }
    if (err.code === 'ER_NO_REFERENCED_ROW_2') { // foreign key, e.g. meal not on this flight
      return renderPage(res, { flightNum, departureDate, form,
        error: 'That meal or seat is not available on this flight.' });
    }
    next(err);
  }
});

module.exports = router;