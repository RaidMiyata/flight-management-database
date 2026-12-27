// Feature: View a trip's itinerary and total cost
// Owner: Nicole (AISE 3309 Group 8, A4)
//
// Step 1  GET  /trips            form asking for the consumer's email
// Step 2  POST /trips            lists that consumer's trips, each with its total cost
// Step 3  POST /trips/itinerary  shows every flight in one trip, in order, and the total

const express = require('express');
const router = express.Router();
const db = require('../db');
const { requireFields } = require('../validate');

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

// One row per trip, with how many active (not cancelled) flights it has and
// what they cost in total. LEFT JOIN keeps trips that have no bookings yet,
// and COALESCE turns their empty SUM (NULL) into 0.
const TRIP_SUMMARY_SQL = `
  SELECT t.tripName, t.destination, t.startDate, t.endDate,
         COUNT(CASE WHEN b.status <> 'Cancelled' THEN 1 END) AS activeFlights,
         COALESCE(SUM(CASE WHEN b.status <> 'Cancelled' THEN b.pricePaid END), 0) AS totalCost
  FROM Trip t
  LEFT JOIN Booking b ON b.email = t.email AND b.tripName = t.tripName
  WHERE t.email = ?`;
const TRIP_SUMMARY_GROUP = `
  GROUP BY t.email, t.tripName, t.destination, t.startDate, t.endDate`;

// Every booking in one trip, joined to its flight, route, both airports,
// seat and meal. Seat is a LEFT JOIN because seatNum can be NULL.
const ITINERARY_SQL = `
  SELECT b.bookingRefNum, b.status AS bookingStatus, b.flightNum, r.airline,
         r.departureCode, dep.city AS departureCity, b.departureDate, r.departureTime,
         r.arrivalCode, arr.city AS arrivalCity, f.arrivalDate, r.arrivalTime,
         f.status AS flightStatus, b.seatNum, s.cabinClass,
         m.description AS meal, b.pricePaid
  FROM Booking b
  JOIN Flight f   ON f.flightNum = b.flightNum AND f.departureDate = b.departureDate
  JOIN Route r    ON r.flightNum = b.flightNum
  JOIN Airport dep ON dep.iataCode = r.departureCode
  JOIN Airport arr ON arr.iataCode = r.arrivalCode
  LEFT JOIN Seat s ON s.flightNum = b.flightNum AND s.departureDate = b.departureDate
                  AND s.seatNum = b.seatNum
  JOIN Meal m     ON m.mealCode = b.mealCode
  WHERE b.email = ? AND b.tripName = ?
  ORDER BY b.departureDate, r.departureTime`;

// Shown on the page so the user knows what went wrong with their input.
function checkInput(body, fields) {
  const missing = requireFields(body, fields);
  if (missing.length) return 'Please fill in: ' + missing.join(', ');
  const email = String(body.email).trim();
  if (email.length > 255 || !EMAIL_PATTERN.test(email)) return 'Please enter a valid email address.';
  if (fields.includes('tripName') && String(body.tripName).trim().length > 100) {
    return 'Trip name is too long (100 characters at most).';
  }
  return null;
}

// Step 1: empty form
router.get('/', (req, res) => {
  res.render('trips', { title: 'Trip itinerary' });
});

// Step 2: list the consumer's trips
router.post('/', async (req, res, next) => {
  const error = checkInput(req.body, ['email']);
  if (error) return res.render('trips', { title: 'Trip itinerary', error, email: req.body.email });
  const email = req.body.email.trim();

  try {
    const [consumers] = await db.query('SELECT fName, lName FROM Consumer WHERE email = ?', [email]);
    if (consumers.length === 0) {
      return res.render('trips', { title: 'Trip itinerary', email, error: 'No account was found with that email.' });
    }
    const [trips] = await db.query(TRIP_SUMMARY_SQL + TRIP_SUMMARY_GROUP + ' ORDER BY t.startDate', [email]);
    res.render('trips', {
      title: 'Trip itinerary',
      email,
      consumer: consumers[0],
      trips,
      error: trips.length === 0 ? 'This account has no trips yet.' : undefined,
    });
  } catch (err) {
    next(err);
  }
});

// Step 3: one trip's itinerary and total cost
router.post('/itinerary', async (req, res, next) => {
  const error = checkInput(req.body, ['email', 'tripName']);
  if (error) return res.render('trips', { title: 'Trip itinerary', error, email: req.body.email });
  const email = req.body.email.trim();
  const tripName = req.body.tripName.trim();

  try {
    const [summary] = await db.query(
      TRIP_SUMMARY_SQL + ' AND t.tripName = ?' + TRIP_SUMMARY_GROUP,
      [email, tripName]
    );
    if (summary.length === 0) {
      return res.render('trips', { title: 'Trip itinerary', email, error: 'That trip was not found for this account.' });
    }
    const [legs] = await db.query(ITINERARY_SQL, [email, tripName]);
    res.render('trips', { title: 'Trip itinerary', email, trip: summary[0], legs });
  } catch (err) {
    next(err);
  }
});

module.exports = router;