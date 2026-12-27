# Flight Booking App — AISE 3309 Group 8 (A4)

Express + MySQL (mysql2) + EJS views.

## Setup

1. Load the database in MySQL Workbench: run `SQL/task3.sql` (schema), then the data dump.
2. In this folder:
   ```
   npm install
   cp .env.example .env      # then put your own MySQL password in .env
   npm run dev               # restarts on file changes; or: npm start
   ```
3. Open http://localhost:3000. The home page shows whether the database connected.

## Layout

| File | What it does |
| --- | --- |
| `server.js` | Starts Express, registers routes, handles 404s and errors |
| `db.js` | Shared MySQL connection pool |
| `validate.js` | `requireFields()` — checks for empty form fields |
| `routes/<feature>.js` | One file per feature (owner named at the top) |
| `routes/check.js` | `/check` — browse any table to confirm a feature worked |
| `views/` | EJS pages; `partials/` holds the shared header/nav and footer |

| Route | Feature | Owner |
| --- | --- | --- |
| `/flights` | Search flights (budget filter) | Nora |
| `/trips` | Trip itinerary + total cost | Nicole |
| `/bookings` | Book a seat (NOT EXISTS check) | Raiden |
| `/manage` | Cancel or change a booking | Michelle |
| `/accounts` | Create account + trip | Isabelle |

## Adding your feature

Work only in your own `routes/<feature>.js` and a new `views/<feature>.ejs`.
The pattern:

```js
// GET: show the form
router.get('/', (req, res) => {
  res.render('myfeature', { title: 'My feature' });
});

// POST: validate, run SQL, show the result or an error
router.post('/', async (req, res, next) => {
  const missing = requireFields(req.body, ['email', 'tripName']);
  if (missing.length) {
    return res.render('myfeature', { title: 'My feature', error: 'Please fill in: ' + missing.join(', ') });
  }
  try {
    const [rows] = await db.query(
      'SELECT * FROM Trip WHERE email = ? AND tripName = ?',
      [req.body.email, req.body.tripName]
    );
    res.render('myfeature', { title: 'My feature', rows, success: 'Done' });
  } catch (err) {
    next(err);   // shows the error page with the MySQL message
  }
});
```

- Start your view with `<%- include('partials/header') %>` and end with
  `<%- include('partials/footer') %>`; passing `error` or `success` shows a coloured message.
- Always use `?` placeholders for user input; never paste values into the SQL string.
- Forms post with `method="post"`; fields arrive in `req.body`.

## Before submitting

- `.env` and `node_modules/` are in `.gitignore`; submit `.env.example` only.
- Export a fresh DUMP after final testing.
