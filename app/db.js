// Shared MySQL connection pool. Use: const db = require('../db');
//   const [rows] = await db.query('SELECT ... WHERE x = ?', [value]);
// Always pass user input as ? parameters, never build SQL strings.
const mysql = require('mysql2/promise');

const pool = mysql.createPool({
  host:     process.env.DB_HOST,
  port:     process.env.DB_PORT || 3306,
  user:     process.env.DB_USER,
  password: process.env.DB_PASSWORD,
  database: process.env.DB_NAME,
  dateStrings: true,        // DATE/TIME come back as 'YYYY-MM-DD' strings
  connectionLimit: 10,
});

module.exports = pool;
