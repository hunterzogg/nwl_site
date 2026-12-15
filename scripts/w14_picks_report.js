// Prints Week 14 Pick'em results for Fun Facts: the longshot guesses (question 137) and each manager's Week 14 score.
const { sql } = require('../server_lib/db');
(async () => {
  const q = (await sql`SELECT id, prompt, correct_option FROM questions WHERE id = 137`).rows[0];
  console.log('Q137', q.prompt, 'actual', q.correct_option);
  const g = (await sql`SELECT manager, choice FROM picks WHERE question_id = 137 ORDER BY manager`).rows;
  g.forEach((r) => console.log('guess', r.manager, r.choice));
  const pts = (await sql`SELECT p.manager, COUNT(*) AS picks FROM picks p JOIN questions q ON q.id=p.question_id WHERE q.week = 14 GROUP BY p.manager ORDER BY p.manager`).rows;
  console.log('w14 pick counts', JSON.stringify(pts));
  const per = (await sql`SELECT q.id, COUNT(*) FILTER (WHERE p.choice = q.correct_option) AS right, COUNT(*) AS n FROM questions q JOIN picks p ON p.question_id=q.id WHERE q.week=14 GROUP BY q.id ORDER BY q.id`).rows;
  console.log('answers matching current correct_option (blank until graded)', JSON.stringify(per));
  process.exit(0);
})();
