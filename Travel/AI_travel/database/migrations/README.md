# Database Migrations

Migration files use the format:

```text
V<yyyyMMdd>__<description>.sql
```

Rules:

- Migrations are append-only and must be safe to apply once.
- Review data impact before execution.
- Record the applied environment and date in the deployment log.
- Application code must remain compatible during rolling deployment.

Apply the current migration:

```powershell
$env:MYSQL_PWD = Read-Host "MySQL password"
mysql -h <host> -u <user> -D travel_ai `
  -e "source database/migrations/V20261206__chat_message_content_longtext.sql"
```
