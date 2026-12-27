// AISE 3309 · Group 8 · A4 — Express server entry point
require('dotenv').config({ quiet: true });
const express = require('express');
const path = require('path');

const app = express();

app.set('view engine', 'ejs');
app.set('views', path.join(__dirname, 'views'));
app.use(express.urlencoded({ extended: false }));   // HTML form posts
app.use(express.static(path.join(__dirname, 'public')));

// Feature routes (one file per owner)
app.use('/',         require('./routes/index'));
app.use('/flights',  require('./routes/flights'));   // Nora     – search flights
app.use('/trips',    require('./routes/trips'));     // Nicole   – itinerary + cost
app.use('/bookings', require('./routes/bookings'));  // Raiden   – book a seat
app.use('/manage',   require('./routes/manage'));    // Michelle – cancel / change
app.use('/accounts', require('./routes/accounts'));  // Isabelle – consumer + trip
app.use('/check',    require('./routes/check'));     // shared   – view table rows

// 404
app.use((req, res) => {
  res.status(404).render('error', { title: 'Not found', message: `No page at ${req.path}` });
});

// Any error passed to next(err) or thrown in an async route
app.use((err, req, res, next) => {
  console.error(err);
  res.status(500).render('error', { title: 'Error', message: err.sqlMessage || err.message });
});

const port = process.env.PORT || 3000;
app.listen(port, () => console.log(`Server running at http://localhost:${port}`));
