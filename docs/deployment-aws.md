# AWS deployment (Lightsail)

Production host: **Lightsail Small 2 GB, `ap-south-1` (Mumbai)**, static IP, Ubuntu 24.04.
Public name: **https://netsentry.noblechicken.me**.

## Topology

```text
Namecheap DNS (A record netsentry)
        |
   Caddy :80/:443 (Let's Encrypt)
        |
   FastAPI 127.0.0.1:8001
        |
   Postgres + Redis + Qdrant (Docker internal network)
```

The app is bound to loopback; only Caddy is public. Do not expose 5432/6333/8001.

## One-time server setup

```bash
# as ubuntu on the instance
sudo bash /tmp/bootstrap_netsentry.sh   # installs Docker, Caddy, UFW, fail2ban, 2 GB swap
git clone --branch arpan https://github.com/Nitingupta0/Misinformation_Spread_India.git /opt/netsentry
cd /opt/netsentry
cp .env.example .env
# set API_MASTER_KEY and POSTGRES_PASSWORD; chmod 600 .env
```

The public demo uses `API_MASTER_KEY=demo-key-2026`; the frontend sends that key
only on the demo hosts listed in `web/assets/js/main.js`.

## Deploy

```bash
cd /opt/netsentry
./deploy/deploy.sh arpan
```

Or push to `main` / `arpan`: `.github/workflows/deploy-aws.yml` runs the same
script over SSH using `LIGHTSAIL_HOST`, `LIGHTSAIL_USER`, `LIGHTSAIL_SSH_KEY`.

## Knowledge base

Qdrant starts empty. Build it either by restoring a snapshot or one time:

```bash
cd /opt/netsentry
sudo docker compose -f docker-compose.yml -f docker-compose.prod.yml stop app
sudo docker compose -f docker-compose.yml -f docker-compose.prod.yml run --rm --no-deps app \
  python -m rag.backfill --max-pages 20 --delay 1
sudo docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d app
```

Do **not** run the resident `ingester` service on the 2 GB host; it is a second
torch process. It is behind the `ingest` profile and should be run as a one-off
with the app stopped.

## DNS / TLS

- Namecheap → Advanced DNS: A record `netsentry` → Lightsail static IP.
- Leave the apex `@` records (GitHub Pages) untouched.
- Caddy obtains and renews the certificate after DNS resolves and 80/443 are open.

## Verification

```bash
curl -fsS https://netsentry.noblechicken.me/v1/health
curl -fsS -H "X-API-Key: demo-key-2026" https://netsentry.noblechicken.me/v1/stories/top?n=5
curl -s -o /dev/null -w '%{http_code}\n' https://netsentry.noblechicken.me/
```

## Cost

Lightsail Small $12/month, 60 GB SSD, 1.5 TB transfer, one IPv4. Optional snapshot
is ~$3/month. No load balancer, NAT, RDS or ECR.
