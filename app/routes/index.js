// Home page: links to every feature + database connection status
const express = require('express');
const db = require('../db');
const router = express.Router();

router.get('/', async (req, res) => {
  let dbStatus;
  try {
    const [rows] = await db.query('SELECT DATABASE() AS name');
    dbStatus = `Connected to ${rows[0].name}`;
  } catch (err) {
    dbStatus = `Not connected: ${err.message}`;
  }
  res.render('index', { title: 'Flight Booking', dbStatus });
});

module.exports = router;
