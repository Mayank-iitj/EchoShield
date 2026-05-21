Deployment Quickstart
=====================

1. Copy `.env.example` to `.env` and set secure values (especially `JWT_SECRET`).

2. Build and start services:

```bash
docker compose -f docker-compose.prod.yml up -d --build
```

3. Check service health:

```bash
docker compose -f docker-compose.prod.yml ps
docker compose -f docker-compose.prod.yml logs -f backend
```

Notes
- Backend is configured to use Postgres in `docker-compose.prod.yml`.
- For production, rotate secrets, enable TLS (reverse proxy), and use an image registry / CI to build/publish images.
