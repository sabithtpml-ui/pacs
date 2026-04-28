# Operations Runbook

## Health Checks
All services run healthchecks locally.
FastAPI endpoint: `curl -k https://localhost/api/health`

## Troubleshooting
- **Database Connection**: Ensure `postgres` is healthy. Run `docker logs pacs-postgres`.
- **Worker Queues**: If metadata isn't syncing or thumbnails aren't generating, check `redis` and celery worker logs.
- **Login Issues**: If authentication fails, review proxy redirect URIs in Authentik matching the host URL.

## Backups
Run `pg_dump` securely from the host machine:
`docker exec pacs-postgres pg_dump -U pacs_user pacs_db > pacs_backup.sql`
