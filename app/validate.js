// Shared input check: returns a list of missing field names (empty = OK).
//   const missing = requireFields(req.body, ['email', 'tripName']);
//   if (missing.length) return res.render(..., { error: 'Missing: ' + missing.join(', ') });
function requireFields(body, fields) {
  return fields.filter((f) => body[f] === undefined || String(body[f]).trim() === '');
}

module.exports = { requireFields };
