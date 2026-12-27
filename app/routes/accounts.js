// Create account and trip — owner: Isabelle
// Two INSERT forms on one page:
//   POST /accounts/consumer -> INSERT INTO Consumer (+ ConsumerPhone), in one transaction
//   POST /accounts/trip     -> INSERT INTO Trip for an existing consumer
// After each insert the page lists that consumer's trips (with a JOIN + GROUP BY
// on bookings) so the result can be checked in the app.
const express = require('express');
const crypto = require('crypto');
const db = require('../db');
const { requireFields } = require('../validate');
const router = express.Router();

const title = 'Create account and trip';

const CONSUMER_FIELDS = ['email', 'password', 'fName', 'lName', 'dateOfBirth',
  'phoneNo', 'street', 'city', 'stateProvince', 'postalCode', 'country'];
const TRIP_FIELDS = ['email', 'tripName', 'destination', 'startDate', 'endDate'];

// Max lengths match the VARCHAR sizes in SQL/task3.sql.
const MAX = { email: 255, password: 255, fName: 50, lName: 50, phoneNo: 20, street: 100,
  city: 60, stateProvince: 60, postalCode: 12, country: 60, tripName: 100, destination: 100 };

// A consumer's trips with how many active bookings each has (for checking the result).
const tripsSQL = `SELECT t.tripName, t.destination, t.startDate, t.endDate,
       COUNT(b.bookingRefNum) AS activeBookings
FROM Trip t
LEFT JOIN Booking b ON b.email = t.email AND b.tripName = t.tripName AND b.status <> 'Cancelled'
WHERE t.email = ?
GROUP BY t.tripName, t.destination, t.startDate, t.endDate
ORDER BY t.startDate, t.tripName`;

// ---------- helpers ----------

// Trim every field; missing fields become ''.
function clean(body, fields) {
  const v = {};
  for (const f of fields) v[f] = typeof body[f] === 'string' ? body[f].trim() : '';
  if (v.email) v.email = v.email.toLowerCase();
  return v;
}

// A real calendar date in YYYY-MM-DD form (rejects 2026-02-30).
function isDate(s) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(s)) return false;
  const d = new Date(s + 'T00:00:00Z');
  return !Number.isNaN(d.getTime()) && d.toISOString().slice(0, 10) === s;
}

function tooLong(v) {
  const over = Object.keys(MAX).filter((f) => v[f] !== undefined && v[f].length > MAX[f]);
  return over.length ? 'Too long: ' + over.join(', ') : null;
}

// Same storage as the generated data: SHA-256 hex (64 characters).
// A production app would use a salted hash such as bcrypt instead.
function hashPassword(pw) {
  return crypto.createHash('sha256').update(pw).digest('hex');
}

async function tripsFor(email) {
  const [rows] = await db.query(tripsSQL, [email]);
  return rows;
}

// Renders the page with both forms; `extra` carries values, messages and results.
function show(res, extra = {}, status = 200) {
  res.status(status).render('accounts', {
    title, consumer: {}, trip: {}, trips: null, tripsEmail: null, ...extra,
  });
}

// ---------- routes ----------

router.get('/', (req, res) => show(res));

// Create a consumer account (and phone number if given).
router.post('/consumer', async (req, res) => {
  const v = clean(req.body, CONSUMER_FIELDS);
  const fail = (error, status = 400) => show(res, { consumer: { ...v, password: '' }, error }, status);

  const missing = requireFields(v, ['email', 'password', 'fName', 'lName', 'dateOfBirth']);
  if (missing.length) return fail('Please fill in: ' + missing.join(', '));
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v.email)) return fail('Enter a valid email address.');
  if (v.password.length < 8) return fail('Password must be at least 8 characters.');
  if (!isDate(v.dateOfBirth)) return fail('Enter a valid date of birth.');
  const today = new Date().toISOString().slice(0, 10);
  if (v.dateOfBirth > today || v.dateOfBirth < '1900-01-01') return fail('Date of birth must be between 1900 and today.');
  if (v.phoneNo && !/^\+?[0-9 ()-]{7,20}$/.test(v.phoneNo)) return fail('Enter a valid phone number, such as +1 519 555 0123.');
  const long = tooLong(v);
  if (long) return fail(long);

  const opt = (s) => (s === '' ? null : s);   // empty optional fields are stored as NULL
  const conn = await db.getConnection();
  try {
    await conn.beginTransaction();
    await conn.query(
      `INSERT INTO Consumer (email, password, fName, lName, dateOfBirth,
                             street, city, stateProvince, postalCode, country)
       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
      [v.email, hashPassword(v.password), v.fName, v.lName, v.dateOfBirth,
        opt(v.street), opt(v.city), opt(v.stateProvince), opt(v.postalCode), opt(v.country)]
    );
    if (v.phoneNo) {
      await conn.query('INSERT INTO ConsumerPhone (email, phoneNo) VALUES (?, ?)', [v.email, v.phoneNo]);
    }
    await conn.commit();
    show(res, {
      success: `Account created for ${v.fName} ${v.lName} (${v.email}). Now create a trip for them below.`,
      trip: { email: v.email },
      trips: [], tripsEmail: v.email,
    });
  } catch (err) {
    await conn.rollback();
    if (err.code === 'ER_DUP_ENTRY') return fail(`An account with ${v.email} already exists.`, 409);
    console.error(err);
    fail('Could not create the account: ' + (err.sqlMessage || err.message), 500);
  } finally {
    conn.release();
  }
});

// Create a trip for an existing consumer.
router.post('/trip', async (req, res) => {
  const v = clean(req.body, TRIP_FIELDS);
  const fail = (error, status = 400) => show(res, { trip: v, error }, status);

  const missing = requireFields(v, ['email', 'tripName']);
  if (missing.length) return fail('Please fill in: ' + missing.join(', '));
  if (v.startDate && !isDate(v.startDate)) return fail('Enter a valid start date.');
  if (v.endDate && !isDate(v.endDate)) return fail('Enter a valid end date.');
  if (v.startDate && v.endDate && v.endDate < v.startDate) return fail('End date cannot be before the start date.');
  const long = tooLong(v);
  if (long) return fail(long);

  try {
    const [found] = await db.query('SELECT fName FROM Consumer WHERE email = ?', [v.email]);
    if (found.length === 0) return fail(`No account found for ${v.email}. Create the account first.`, 404);

    await db.query(
      `INSERT INTO Trip (email, tripName, destination, startDate, endDate)
       VALUES (?, ?, ?, ?, ?)`,
      [v.email, v.tripName, v.destination || null, v.startDate || null, v.endDate || null]
    );
    show(res, {
      success: `Trip "${v.tripName}" created for ${found[0].fName}.`,
      trip: { email: v.email },
      trips: await tripsFor(v.email), tripsEmail: v.email,
    });
  } catch (err) {
    if (err.code === 'ER_DUP_ENTRY') {
      return fail(`${v.email} already has a trip called "${v.tripName}". Choose another name.`, 409);
    }
    console.error(err);
    fail('Could not create the trip: ' + (err.sqlMessage || err.message), 500);
  }
});

// Look up an existing consumer's trips (used to check the result; not a separate feature).
router.get('/trips', async (req, res) => {
  const email = typeof req.query.email === 'string' ? req.query.email.trim().toLowerCase() : '';
  if (!email) return show(res, { error: 'Enter an email to look up.' }, 400);
  try {
    show(res, { trip: { email }, trips: await tripsFor(email), tripsEmail: email });
  } catch (err) {
    console.error(err);
    show(res, { error: 'Could not load trips: ' + (err.sqlMessage || err.message) }, 500);
  }
});

module.exports = router;
