# Sutafarm Website Deployment Guide

This folder is now arranged for a Debian Linux VM:

- `app.py` - Flask website
- `wsgi.py` - Gunicorn entrypoint
- `requirements.txt` - Python dependencies
- `static/site/` - homepage images extracted from the supplied HTML
- `static/goats/` - goat listing images used by the inquiry cards
- `instance/` - local SQLite database folder
- `Caddyfile` - Caddy reverse proxy config
- `sutafarm.service` - systemd service for Gunicorn
- `.env.example` - environment variable template
- `_archive/` - old Windows/static/backups; do not deploy this folder

## 1. Create the Google Cloud VM

Create a Debian VM in Google Cloud Compute Engine.

Recommended basics:

- OS: Debian 12
- Machine: e2-micro or e2-small to start
- Firewall: allow HTTP and HTTPS traffic
- Network tags, if using manual firewall rules: `http-server`, `https-server`

If you prefer `gcloud`, create firewall rules like:

```bash
gcloud compute firewall-rules create allow-http \
  --allow=tcp:80 \
  --source-ranges=0.0.0.0/0 \
  --target-tags=http-server

gcloud compute firewall-rules create allow-https \
  --allow=tcp:443 \
  --source-ranges=0.0.0.0/0 \
  --target-tags=https-server
```

## 2. SSH into the VM

```bash
gcloud compute ssh YOUR_VM_NAME --zone YOUR_ZONE
```

Or use the SSH button in the Google Cloud Console.

## 3. Install system packages

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip curl debian-keyring debian-archive-keyring apt-transport-https
```

Install Caddy from the official Caddy Debian repo:

```bash
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | sudo gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' | sudo tee /etc/apt/sources.list.d/caddy-stable.list
sudo apt update
sudo apt install -y caddy
```

## 4. Upload the website files

From your local machine, upload only the deploy files. Do not upload `_archive/`.

```bash
gcloud compute scp --recurse app.py wsgi.py requirements.txt static instance Caddyfile sutafarm.service .env.example YOUR_VM_NAME:/tmp/sutafarm --zone YOUR_ZONE
```

On the VM:

```bash
sudo mkdir -p /opt/sutafarm
sudo cp -r /tmp/sutafarm/* /opt/sutafarm/
sudo chown -R www-data:www-data /opt/sutafarm
```

## 5. Create the Python virtual environment

```bash
cd /opt/sutafarm
sudo -u www-data python3 -m venv venv
sudo -u www-data ./venv/bin/pip install --upgrade pip
sudo -u www-data ./venv/bin/pip install -r requirements.txt
```

## 6. Configure secrets

Create the real `.env` file:

```bash
sudo cp /opt/sutafarm/.env.example /opt/sutafarm/.env
sudo nano /opt/sutafarm/.env
```

Set:

```bash
SECRET_KEY=make-this-a-long-random-string
MAIL_USERNAME=sutafarm960@gmail.com
MAIL_PASSWORD=your-gmail-app-password
MAIL_DEFAULT_SENDER=sutafarm960@gmail.com
INQUIRY_RECIPIENT=sutafarm960@gmail.com
```

Lock down the file:

```bash
sudo chown www-data:www-data /opt/sutafarm/.env
sudo chmod 600 /opt/sutafarm/.env
```

## 7. Install and start the Flask service

```bash
sudo cp /opt/sutafarm/sutafarm.service /etc/systemd/system/sutafarm.service
sudo systemctl daemon-reload
sudo systemctl enable --now sutafarm
sudo systemctl status sutafarm
```

Test locally on the VM:

```bash
curl http://127.0.0.1:8000
```

## 8. Configure Caddy

## 8a. Point GoDaddy DNS to the VM

In GoDaddy, add or edit DNS records so your domain points to the Google Cloud VM external IP:

```text
136.112.106.90
```

Steps:

1. Sign in to GoDaddy.
2. Open your Domain Portfolio.
3. Select your domain.
4. Select DNS to view DNS records.
5. Add or edit the root domain A record:

```text
Type: A
Name: @
Value: 136.112.106.90
TTL: 600 seconds or default
```

6. Add or edit the `www` record. Use either an A record:

```text
Type: A
Name: www
Value: 136.112.106.90
TTL: 600 seconds or default
```

Or use a CNAME record:

```text
Type: CNAME
Name: www
Value: @
TTL: 600 seconds or default
```

Use one `www` option, not both. If GoDaddy already has parked-domain A records for `@` or `www`, edit those records instead of adding duplicates.

DNS can update quickly, but allow up to 24-48 hours for full propagation. Caddy can only issue HTTPS certificates after the domain resolves to the VM and Google Cloud firewall allows ports 80 and 443.

Check DNS from your computer:

```bash
nslookup yourdomain.com
nslookup www.yourdomain.com
```

Both should eventually show:

```text
136.112.106.90
```

## 8b. Configure Caddy

For testing by IP address, edit `/etc/caddy/Caddyfile` to:

```caddyfile
:80 {
    reverse_proxy 127.0.0.1:8000
}
```

For a real domain, point DNS `A` record to the VM external IP, then use:

```caddyfile
yourdomain.com {
    reverse_proxy 127.0.0.1:8000
}
```

Apply Caddy config:

```bash
sudo caddy validate --config /etc/caddy/Caddyfile
sudo systemctl reload caddy
sudo systemctl status caddy
```

## 9. Open the site

Open:

- `http://YOUR_VM_EXTERNAL_IP` for IP testing
- `https://yourdomain.com` after DNS is pointed at the VM

Caddy will automatically request HTTPS certificates for a real domain once DNS is correct and ports 80/443 are open.

## Useful commands

View Flask logs:

```bash
sudo journalctl -u sutafarm -f
```

Restart after code changes:

```bash
sudo systemctl restart sutafarm
```

Reload Caddy after Caddyfile changes:

```bash
sudo systemctl reload caddy
```

