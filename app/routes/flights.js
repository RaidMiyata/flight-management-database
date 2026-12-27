// Search flights — owner: Nora
const express = require('express');
const db = require('../db');
const { requireFields } = require('../validate');
const router = express.Router();

const title = 'Search flights';
const searchSQL = `SELECT f.flightNum, r.airline, r.departureCode, r.arrivalCode,
       f.departureDate, r.departureTime, f.arrivalDate, r.arrivalTime,
       f.status, fa.cabinClass, fa.baseFare + fa.taxesFees AS totalFare, fa.currency
FROM Route r
JOIN Flight f ON r.flightNum = f.flightNum
JOIN Fare fa ON f.flightNum = fa.flightNum AND f.departureDate = fa.departureDate
WHERE r.departureCode = ? AND r.arrivalCode = ?
  AND f.departureDate = ?
  AND f.status IN ('Scheduled', 'Delayed', 'Boarding')
  AND fa.currency = 'CAD' AND fa.baseFare + fa.taxesFees <= ?
ORDER BY totalFare, r.departureTime, f.flightNum, fa.cabinClass`;

router.get('/', (req, res) => {
  res.render('flights', { title, values: {}, rows: null });
});

router.post('/', async (req, res) => {
  const fields = ['departureCode', 'arrivalCode', 'departureDate', 'budget'];
  const values = {};
  for (const field of fields) {
    values[field] = typeof req.body[field] === 'string' ? req.body[field].trim() : '';
  }
  values.departureCode = values.departureCode.toUpperCase();
  values.arrivalCode = values.arrivalCode.toUpperCase();
  const fail = (error, status = 400) => res.status(status).render('flights', { title, values, rows: null, error });
  if (requireFields(values, fields).length) return fail('Please fill in all fields.');
  if (!/^[A-Z]{3}$/.test(values.departureCode) || !/^[A-Z]{3}$/.test(values.arrivalCode)) {
    return fail('Enter three-letter airport codes, such as YYZ.');
  }
  if (values.departureCode === values.arrivalCode) return fail('Departure and arrival airports must be different.');
  const date = new Date(values.departureDate + 'T00:00:00Z');
  if (!/^\d{4}-\d{2}-\d{2}$/.test(values.departureDate) || values.departureDate < '1000-01-01' ||
      Number.isNaN(date.getTime()) || date.toISOString().slice(0, 10) !== values.departureDate) {
    return fail('Enter a valid departure date.');
  }
  if (!/^\d{1,9}(\.\d{1,2})?$/.test(values.budget)) return fail('Enter a non-negative CAD budget with up to two decimal places.');
  try {
    const [airports] = await db.query('SELECT iataCode FROM Airport WHERE iataCode IN (?, ?)', [values.departureCode, values.arrivalCode]);
    if (airports.length !== 2) return fail('One or both airport codes are not in the database.');
    const [rows] = await db.query(searchSQL, [values.departureCode, values.arrivalCode, values.departureDate, values.budget]);
    res.render('flights', { title, values, rows });
  } catch (err) {
    console.error(err);
    return fail('Unable to search flights. Please check the database connection and try again.', 500);
  }
});

module.exports = router;
