# HTTPS Setup for DIAMI

This document explains the HTTPS setup for the DIAMI Docker container with haproxy integration.

## Overview

The DIAMI container is configured to run on **HTTPS (port 443)** internally. The host port 5000 maps to the container port 443. HAProxy on the server handles HTTP-to-HTTPS redirection at the host level—this provides a cleaner architecture where the container only manages HTTPS.

## Ports

- **Container Port 443 (HTTPS)**: Only port exposed inside container
- **Host Port 5000**: Maps to container port 443 (internal HTTPS)
- **External Access**: HAProxy on server listens on standard HTTPS (443), forwards to host:5000

## SSL Certificates

### Location
```
/home/ymeer/project/diami/certs/
├── cert.pem   (Public certificate)
└── key.pem    (Private key)
```

### Certificate Details
- **Type**: Self-signed X.509
- **Algorithm**: RSA 4096-bit
- **Subject**: CN = localhost
- **Valid for**: 365 days from generation date
- **Purpose**: Local network HTTPS access

### Regenerating Certificates

To create new self-signed certificates (if needed):

```bash
cd /home/ymeer/project/diami/certs

# Generate new certificate (valid for 365 days)
openssl req -x509 -newkey rsa:4096 -nodes \
  -out cert.pem -keyout key.pem -days 365 \
  -subj "/CN=localhost"

# Verify certificate
openssl x509 -in cert.pem -text -noout
```

## Accessing DIAMI over HTTPS

### From Desktop/Laptop

```bash
# Using curl (ignore self-signed cert warning)
curl -sk https://localhost:443/

# Using curl with certificate verification disabled
curl --insecure https://localhost:443/

# Using curl with CA bundle
# First, export the certificate
openssl x509 -in certs/cert.pem -outform PEM > certs/ca-bundle.crt
# Then use it
curl --cacert certs/ca-bundle.crt https://localhost:443/
```

### From Mobile Device on Local Network

Access via haproxy on the server (handles HTTP-to-HTTPS redirect):
```
https://<YOUR_COMPUTER_IP>
```

**Note**: Mobile browsers will show a certificate warning because the certificate is self-signed. This is **normal and expected**. Tap "Continue" or "Accept" to proceed.

### Direct Container Access (for testing)
If haproxy is not yet configured, access container directly via:
```
https://<YOUR_COMPUTER_IP>:5000
```
(Host port 5000 maps to container port 443)

#### iOS Safari
1. Open Safari
2. Navigate to `https://<YOUR_IP>` (haproxy on server)
3. You'll see a certificate warning
4. Tap "Show Details"
5. Tap "Visit Website" to proceed
6. Optional: Add to Home Screen for app-like experience

#### Android Chrome
1. Open Chrome
2. Navigate to `https://<YOUR_IP>` (haproxy on server)
3. You'll see "Your connection is not private"
4. Tap "Advanced"
5. Tap "Proceed to (unsafe)"
6. The app will load

## Docker Configuration

### docker-compose.yml

The `docker-compose.yml` file includes:

```yaml
ports:
  - "5000:443"    # Host 5000 → Container 443 (HTTPS only)

volumes:
  - ./certs:/app/certs:ro  # Mount certificates (read-only)
```

Port mapping explanation:
- Container listens on 443 (HTTPS only)
- Host port 5000 maps to container port 443
- External traffic through haproxy on server (listens on 443, forwards to host:5000)

### Dockerfile

The `Dockerfile` includes:

```dockerfile
EXPOSE 443

CMD ["sh", "-c", "gunicorn --bind 0.0.0.0:443 --certfile=/app/certs/cert.pem --keyfile=/app/certs/key.pem --workers 2 --timeout 30 app:app"]
```

**Logic**:
- Always runs HTTPS on port 443 (certificates required)
- Gunicorn binds to 0.0.0.0:443 (all interfaces)
- Container assumes certs are mounted at `/app/certs/`

## API Endpoints

All endpoints work identically over HTTPS (port 443).

### HTTPS Examples

```bash
# Local testing via host port 5000 (maps to container 443)
# Log an event
curl -sk -X POST https://localhost:5000/api/log \
  -H "Content-Type: application/json" \
  -d '{"event_type":"Milk"}'

# Retrieve today's events
curl -sk https://localhost:5000/api/events

# Delete an event
curl -sk -X DELETE https://localhost:5000/api/events/1

# Health check
curl -sk https://localhost:5000/health
```

### Haproxy Access (from other devices)

```bash
# Via haproxy on server (standard HTTPS port 443)
curl -k -X POST https://<SERVER_IP>/api/log \
  -H "Content-Type: application/json" \
  -d '{"event_type":"Milk"}'
```

## Troubleshooting

### Certificate Warning on Mobile

**Problem**: Mobile browser shows "untrusted certificate" warning.

**Solution**: This is expected for self-signed certificates. The certificate is valid for local network use. Tap "Continue" or "Accept" to proceed. The connection is encrypted and secure.

### Container Running on HTTP Instead of HTTPS

**Problem**: Container seems to not be running on HTTPS.

**Cause**: This shouldn't happen with current setup—container always requires HTTPS.

**Solution**:
1. Verify certificates exist: `ls -la /home/ymeer/project/diami/certs/`
2. Verify volume mount in `docker-compose.yml`: `- ./certs:/app/certs:ro`
3. Restart container: `docker compose down && docker compose up -d`
4. Check logs: `docker compose logs diami-app`
5. Verify port mapping: `docker ps --filter "name=diami"` (should show `5000->443/tcp`)

### HTTPS Connection Refused

**Problem**: Connection to port 5000 (or 443 on haproxy) refused.

**Cause**: Container not running, wrong port mapping, or network issue.

**Solution**:
1. Check container status: `docker ps | grep diami`
2. Verify port mapping: `docker ps --filter "name=diami"` (should show `5000->443/tcp`)
3. Check logs: `docker compose logs diami-app`
4. Verify certificates mounted: `docker exec diami-app ls /app/certs/`
5. Test health locally: `curl -sk https://localhost:5000/health`

### Browser Shows "NET::ERR_CERT_AUTHORITY_INVALID"

**Problem**: Browser security warning about certificate authority.

**Solution**: This is expected for self-signed certificates on local networks.
- Chrome: Click "Advanced" → "Proceed to (unsafe)"
- Firefox: Click "Advanced" → "Accept the Risk and Continue"
- Safari: Click "Show Details" → "Visit Website"

## Security Considerations

### Self-Signed Certificates

Self-signed certificates are **suitable** for:
- ✅ Local network development
- ✅ Family use on home network
- ✅ Testing and staging
- ✅ Encrypted communication on trusted networks

Self-signed certificates are **NOT suitable** for:
- ❌ Public internet deployment
- ❌ Untrusted network access
- ❌ Production servers
- ❌ Scenarios requiring trusted third-party verification

### Certificate Renewal

The current certificate is valid until **March 26, 2027**. To renew:

```bash
cd /home/ymeer/project/diami/certs
rm cert.pem key.pem
# Regenerate using the command in "Regenerating Certificates" section above
docker compose down && docker compose up -d
```

### Production Deployment

For internet-facing deployment:
1. **Obtain a real SSL certificate** from a trusted Certificate Authority (CA)
2. **Use Let's Encrypt** (free, automated) via Certbot
3. **Replace** the self-signed certificate with the real one
4. **Update** the certificate renewal process in your deployment pipeline

Example with Let's Encrypt:
```bash
certbot certonly --standalone -d yourdomain.com
# Copy certificates to ./certs/
cp /etc/letsencrypt/live/yourdomain.com/fullchain.pem certs/cert.pem
cp /etc/letsencrypt/live/yourdomain.com/privkey.pem certs/key.pem
```

## Quick Reference

| Action | Command |
|--------|---------|
| Start with HTTPS | `docker compose up -d` |
| Access via haproxy (mobile) | `https://<SERVER_IP>` (standard 443) |
| Access direct container (testing) | `https://<SERVER_IP>:5000` |
| Test HTTPS health | `curl -sk https://localhost:5000/health` |
| Check port mapping | `docker ps --filter "name=diami"` |
| Check certificate | `openssl x509 -in certs/cert.pem -text` |
| Regenerate cert | `cd certs && openssl req -x509 ...` |
| View container logs | `docker compose logs -f diami-app` |
| Stop container | `docker compose down` |

## Additional Resources

- [SSL/TLS Basics](https://en.wikipedia.org/wiki/Transport_Layer_Security)
- [Self-Signed Certificates](https://en.wikipedia.org/wiki/Self-signed_certificate)
- [Let's Encrypt](https://letsencrypt.org/)
- [Gunicorn SSL Configuration](https://docs.gunicorn.org/en/latest/source/gunicorn.app.wsgiapp.html)

---

**DIAMI HTTPS Setup** - Secure local network access for newborn care event logging.
