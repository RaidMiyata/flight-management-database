// Shared check view (not one of the 5 features): shows table rows so each
// feature's result can be confirmed in the app.
//   /check                              -> list of tables + row counts
//   /check/Booking                      -> first 50 rows
//   /check/Booking?col=email&val=a@b.ca -> rows where email = 'a@b.ca'
const express = require('express');
const db = require('../db');
const router = express.Router();

// Whitelist: table names can't be ? parameters, so only these are allowed.
const TABLES = [
  'Consumer', 'ConsumerPhone', 'LoyaltyMember', 'Airport', 'AirportTerminal',
  'Trip', 'Route', 'Flight', 'InternationalFlight', 'Fare', 'FlightConnection',
  'Seat', 'Meal', 'FlightMeal', 'Booking',
];

router.get('/', async (req, res, next) => {
  try {
    const counts = [];
    for (const t of TABLES) {
      const [rows] = await db.query(`SELECT COUNT(*) AS n FROM ${t}`);
      counts.push({ table: t, n: rows[0].n });
    }
    res.render('check-list', { title: 'Check tables', counts });
  } catch (err) { next(err); }
});

router.get('/:table', async (req, res, next) => {
  const table = TABLES.find((t) => t.toLowerCase() === req.params.table.toLowerCase());
  if (!table) return res.status(404).render('error', { title: 'Unknown table', message: req.params.table });

  try {
    const [cols] = await db.query(`SHOW COLUMNS FROM ${table}`);
    const columns = cols.map((c) => c.Field);
    const { col, val } = req.query;

    let rows;
    if (col && val && columns.includes(col)) {
      [rows] = await db.query(`SELECT * FROM ${table} WHERE ${col} = ? LIMIT 50`, [val]);
    } else {
      [rows] = await db.query(`SELECT * FROM ${table} LIMIT 50`);
    }
    res.render('check-table', { title: table, table, columns, rows, col, val });
  } catch (err) { next(err); }
});

module.exports = router;
