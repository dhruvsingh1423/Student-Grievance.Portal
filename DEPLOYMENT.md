# Deployment

## Docker
```bash
docker build -t gbu-resolve .
docker run -p 8080:8080 gbu-resolve
```

## Render
1. Push this folder to a GitHub repository.
2. In Render, create a Blueprint and select the repository.
3. Render reads `render.yaml` and deploys the Docker service.
4. Open `/api/health` to verify the deployment.

## Important production notes
SQLite is suitable for this screening prototype. A real university deployment should use managed PostgreSQL, persistent sessions, SSO, HTTPS, a transactional email provider, file storage, backups and audit-log retention. Change the demo admin password before any public deployment.
