// Measures the speed of the shop with realistic amounts of data (P15-T03).
//
//   node tests/load/run.mjs [requests per second]
//
// Starts its own copy of the shop with 2 CPUs for each service, fills it, sends the load with k6, and removes everything again.
// Ends with exit code 99 if a goal in shop.js is missed. A computer that is busy with other things gives bad numbers.

import { spawnSync } from 'node:child_process'
import { PROJECT, ROOT, SHOP, compose, env, shopSql, start, stop } from '../support/environment.mjs'

const peak = process.argv[2] ?? '100'
env.TRACING_SAMPLING = '0.1' // as in production
env.SPRING_PROFILES_ACTIVE = ''

let exitCode = 1
try {
  await start('redis', 'rabbitmq', 'prometheus', 'tempo')
  compose('cp', `${ROOT}tests/load/seed.sql`, 'postgres:/tmp/seed.sql')
  compose('exec', '-T', 'postgres', 'psql', '-q', '-v', 'ON_ERROR_STOP=1', '-U', 'shopsphere', '-f', '/tmp/seed.sql')
  shopSql('CREATE EXTENSION pg_stat_statements')

  const result = spawnSync('docker', ['run', '--rm', '--network', `${PROJECT}-network`, '-v', `${ROOT}tests/load:/load:ro`,
    '-e', 'API_URL=http://gateway:8080', '-e', `PEAK=${peak}`, 'grafana/k6:2.4.0', 'run', '--quiet', '/load/shop.js'], { stdio: 'inherit' })
  exitCode = result.status

  console.log(compose('logs', '--since', '3m', ...SHOP).split('\n').filter((line) => line.includes('Unhandled exception')).slice(0, 5).join('\n'))
  console.log('\nThe statements that took the most time in PostgreSQL (calls, average ms, total ms):')
  console.log(shopSql(`SELECT calls, round(mean_exec_time::numeric, 2), round(total_exec_time::numeric), left(regexp_replace(query, '\\s+', ' ', 'g'), 150)
    FROM pg_stat_statements WHERE query NOT LIKE 'INSERT INTO%generate_series%' ORDER BY total_exec_time DESC LIMIT 12`))
} finally {
  stop()
}
process.exit(exitCode)
