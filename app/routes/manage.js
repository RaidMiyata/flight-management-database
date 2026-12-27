// Cancel or change a booking — owner: Michelle
// Cancel a booking or change its seat / meal (UPDATE).
const express = require('express');
const db = require('../db');
const { requireFields } = require('../validate');
const router = express.Router();

const title = 'Cancel or change a booking';
const REF_PATTERN = /^[A-Z0-9]{6}$/;      // e.g. K7Q2XM
const SEAT_PATTERN = /^\d{1,2}[A-Z]$/;    // e.g. 6F, 12A
const MEAL_PATTERN = /^[A-Z]{4}$/;        // IATA meal code, e.g. VGML

// One booking with its flight and meal details (Booking + Flight + Route + Meal)
const bookingSQL = `SELECT b.bookingRefNum, b.status, b.email, b.tripName, b.pricePaid,
       b.flightNum, b.departureDate, r.departureCode, r.arrivalCode, f.status AS flightStatus,
       b.seatNum, b.mealCode, m.description AS mealDescription
FROM Booking b
JOIN Flight f ON f.flightNum = b.flightNum AND f.departureDate = b.departureDate
JOIN Route r  ON r.flightNum = b.flightNum
JOIN Meal m   ON m.mealCode = b.mealCode
WHERE b.bookingRefNum = ?`;

// Seats on the flight that no active booking holds, by row number (1A, 5B, 20A)
const freeSeatsSQL = `SELECT s.seatNum, s.cabinClass, s.seatType
FROM Seat s
WHERE s.flightNum = ? AND s.departureDate = ?
  AND NOT EXISTS (SELECT * FROM Booking b
                  WHERE b.flightNum = s.flightNum
                    AND b.departureDate = s.departureDate
                    AND b.seatNum = s.seatNum
                    AND b.status <> 'Cancelled')
ORDER BY CAST(s.seatNum AS UNSIGNED), s.seatNum`;

// Meals offered on the flight
const mealsSQL = `SELECT m.mealCode, m.description, m.price
FROM FlightMeal fm
JOIN Meal m ON m.mealCode = fm.mealCode
WHERE fm.flightNum = ? AND fm.departureDate = ?
ORDER BY m.mealCode`;

// Load everything the page shows for one booking (null if not found)
async function loadBooking(ref) {
  const [rows] = await db.query(bookingSQL, [ref]);
  if (!rows.length) return null;
  const booking = rows[0];
  const [freeSeats] = await db.query(freeSeatsSQL, [booking.flightNum, booking.departureDate]);
  const [meals] = await db.query(mealsSQL, [booking.flightNum, booking.departureDate]);
  return { booking, freeSeats, meals };
}

// Trim and upper-case the fields this feature uses
function readValues(body, fields) {
  const values = {};
  for (const field of fields) {
    values[field] = typeof body[field] === 'string' ? body[field].trim().toUpperCase() : '';
  }
  return values;
}

// Render the page; `data` is the result of loadBooking (or null)
function render(res, values, data, extra = {}, status = 200) {
  res.status(status).render('manage', {
    title, values,
    booking: data ? data.booking : null,
    freeSeats: data ? data.freeSeats : [],
    meals: data ? data.meals : [],
    ...extra,
  });
}

// Shared checks: reference present, well-formed, and the booking exists.
// Returns the loaded data, or null after rendering an error.
async function checkBooking(res, values, needed) {
  if (requireFields(values, needed).length) {
    render(res, values, null, { error: 'Please fill in all fields.' }, 400);
    return null;
  }
  if (!REF_PATTERN.test(values.ref)) {
    render(res, values, null, { error: 'A booking reference is 6 letters or digits, such as K7Q2XM.' }, 400);
    return null;
  }
  const data = await loadBooking(values.ref);
  if (!data) {
    render(res, values, null, { error: `No booking found with reference ${values.ref}.` }, 404);
    return null;
  }
  return data;
}

// ---- Page ----
router.get('/', (req, res) => {
  render(res, {}, null);
});

// ---- Look up a booking ----
router.post('/', async (req, res) => {
  const values = readValues(req.body, ['ref']);
  try {
    const data = await checkBooking(res, values, ['ref']);
    if (data) render(res, values, data);
  } catch (err) {
    console.error(err);
    render(res, values, null, { error: 'Unable to load the booking. Please check the database connection and try again.' }, 500);
  }
});

// ---- Cancel (UPDATE status) ----
router.post('/cancel', async (req, res) => {
  const values = readValues(req.body, ['ref']);
  try {
    const data = await checkBooking(res, values, ['ref']);
    if (!data) return;
    if (data.booking.status === 'Cancelled') {
      return render(res, values, data, { error: `Booking ${values.ref} is already cancelled.` }, 409);
    }
    await db.query(
      `UPDATE Booking SET status = 'Cancelled'
       WHERE bookingRefNum = ? AND status <> 'Cancelled'`,
      [values.ref]
    );
    const seat = data.booking.seatNum ? ` Seat ${data.booking.seatNum} is free again.` : '';
    render(res, values, await loadBooking(values.ref), { success: `Booking ${values.ref} was cancelled.${seat}` });
  } catch (err) {
    console.error(err);
    render(res, values, null, { error: 'Unable to cancel the booking. Please try again.' }, 500);
  }
});

// ---- Change seat (UPDATE seatNum) ----
router.post('/seat', async (req, res) => {
  const values = readValues(req.body, ['ref', 'seatNum']);
  let data;
  try {
    data = await checkBooking(res, values, ['ref', 'seatNum']);
    if (!data) return;
    const fail = (error, status = 400) => render(res, values, data, { error }, status);
    if (data.booking.status === 'Cancelled') return fail(`Booking ${values.ref} is cancelled, so it cannot be changed.`, 409);
    if (!SEAT_PATTERN.test(values.seatNum)) return fail('Enter a seat as a row number and a letter, such as 6F.');
    if (data.booking.seatNum === values.seatNum) return fail(`Booking ${values.ref} is already in seat ${values.seatNum}.`);

    await db.query('UPDATE Booking SET seatNum = ? WHERE bookingRefNum = ?', [values.seatNum, values.ref]);
    const from = data.booking.seatNum || 'no seat';
    render(res, values, await loadBooking(values.ref), { success: `Booking ${values.ref} moved from ${from} to seat ${values.seatNum}.` });
  } catch (err) {
    // Trigger trg_booking_seat_update: another active booking holds this seat
    if (err.sqlState === '45000') {
      return render(res, values, data, { error: `Seat ${values.seatNum} is already taken on this flight. Choose a free seat.` }, 409);
    }
    // Foreign key fk_booking_seat: no such seat on this flight
    if (err.errno === 1452) {
      return render(res, values, data, { error: `Seat ${values.seatNum} does not exist on this flight.` }, 400);
    }
    console.error(err);
    render(res, values, data, { error: 'Unable to change the seat. Please try again.' }, 500);
  }
});

// ---- Change meal (UPDATE mealCode) ----
router.post('/meal', async (req, res) => {
  const values = readValues(req.body, ['ref', 'mealCode']);
  let data;
  try {
    data = await checkBooking(res, values, ['ref', 'mealCode']);
    if (!data) return;
    const fail = (error, status = 400) => render(res, values, data, { error }, status);
    if (data.booking.status === 'Cancelled') return fail(`Booking ${values.ref} is cancelled, so it cannot be changed.`, 409);
    if (!MEAL_PATTERN.test(values.mealCode)) return fail('Choose a meal from the list.');
    if (data.booking.mealCode === values.mealCode) return fail(`Booking ${values.ref} already has meal ${values.mealCode}.`);

    await db.query('UPDATE Booking SET mealCode = ? WHERE bookingRefNum = ?', [values.mealCode, values.ref]);
    render(res, values, await loadBooking(values.ref), { success: `Booking ${values.ref} meal changed to ${values.mealCode}.` });
  } catch (err) {
    // Foreign key fk_booking_flightmeal: the meal is not offered on this flight
    if (err.errno === 1452) {
      return render(res, values, data, { error: `Meal ${values.mealCode} is not offered on this flight.` }, 400);
    }
    console.error(err);
    render(res, values, data, { error: 'Unable to change the meal. Please try again.' }, 500);
  }
});

module.exports = router;
