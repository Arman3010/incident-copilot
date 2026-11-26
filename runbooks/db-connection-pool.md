# Database Connection Pool Exhausted
Severity: high

## Symptoms
Requests failing because no database connection is available; pool timeout, too many connections, connection refused by the database.

## Likely causes
- Connection leak: connections not returned to the pool
- Slow queries holding connections too long
- Pool size too small for current concurrency
- Database max_connections reached

## Diagnosis
1. Check active versus idle connections in pg_stat_activity or SHOW PROCESSLIST
2. Find long running queries and lock waits
3. Check application pool metrics (active, idle, waiting)
4. Confirm no recent deploy changed pool settings

## Remediation
1. Terminate stuck or idle-in-transaction sessions
2. Increase pool size within the database max_connections limit
3. Add a connection timeout and fix the leaking code path
4. Add a pooler such as PgBouncer if many services connect
