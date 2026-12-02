# API Documentation — Phase 1

Base path: `/api/v1`

## Implemented endpoints

### GET `/health`
Returns API liveness and non-secret service metadata.

Example:

```json
{
  "status": "ok",
  "service": "AmanatVote API",
  "environment": "development"
}
```

### GET `/health/database`
Checks whether the configured PostgreSQL connection can execute `SELECT 1`.

Possible success response:

```json
{ "status": "connected", "database": "neon_postgresql" }
```

Possible unconfigured response:

```json
{ "status": "not_configured", "database": "neon_postgresql" }
```

An unavailable configured database returns HTTP 503 without exposing driver exceptions or credentials.

## Not implemented yet

Authentication, voters, face enrollment, credential issuance, voting, results and audit endpoints are intentionally deferred to later phases.
