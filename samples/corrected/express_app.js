// Safer educational patterns. This is a scanner fixture, not a complete server.
const express = require('express');
const app = express();
app.get('/users', (req, res) => {
  db.query('SELECT * FROM users WHERE id=?', [req.query.id]);
  res.json({ message: req.query.message });
});
// Command execution has been removed.
