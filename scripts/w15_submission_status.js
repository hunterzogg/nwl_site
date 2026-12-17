// Read-only: how many Week 15 Pick'em questions each manager has answered (counts only, no choices).
const { sql } = require('../server_lib/db');
(async () => {
  const total = (await sql`SELECT COUNT(*) AS n FROM questions WHERE week = 15 AND published = true`).rows[0].n;
  const core = (await sql`SELECT COUNT(*) AS n FROM questions WHERE week = 15 AND published = true AND id <= 148`).rows[0].n;
  console.log('week 15 questions', total, '(bracket core', core + ')');
  const rows = (await sql`SELECT m.name, COUNT(p.question_id) FILTER (WHERE q.id <= 148) AS core, COUNT(p.question_id) AS total
    FROM managers m LEFT JOIN picks p ON p.manager = m.name LEFT JOIN questions q ON q.id = p.question_id AND q.week = 15
    WHERE q.id IS NOT NULL OR p.question_id IS NULL GROUP BY m.name ORDER BY m.name`).rows;
  rows.forEach((r) => console.log(r.name, 'bracket', r.core, 'total', r.total));
  process.exit(0);
})();
