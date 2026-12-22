// INTENTIONALLY VULNERABLE — educational scanner input, do not deploy or run.
const express = require('express');
const { exec } = require('child_process');
const app = express();
app.get('/users', (req, res) => {
  const id = req.query.id;
  db.query(`SELECT * FROM users WHERE id=${id}`);
  res.send(req.query.message);
});
app.get('/command', (req, res) => {
  const command = req.query.command;
  exec(command);
});
