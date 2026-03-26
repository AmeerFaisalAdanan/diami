# DIAMI Quick Start Guide

## 5-Minute Setup

### 1. Start the App
```bash
cd /home/ymeer/project/diami
docker compose up -d
```

### 2. Find Your Computer's IP
```bash
# Linux
hostname -I

# Mac
ifconfig | grep inet
```

### 3. Access on Mobile Device (HTTPS via haproxy)
HAProxy on the server manages HTTP-to-HTTPS redirection. Access via:
```
https://<YOUR_IP>
```
(Standard HTTPS port 443)

**Note**: You'll see a certificate warning (self-signed). Tap "Continue" or "Accept Risk" to proceed.

### Port Mapping Details
- **Host port 5000** → **Container port 443** (HTTPS only)
- **External traffic**: Haproxy on server listens on port 443, forwards to host:5000
- **Local testing**: `curl -sk https://localhost:5000/health`

## Usage

### Logging Events (2 AM Edition)
- **Milk**: Hold on top zone for 0.6 seconds → Feel vibration
- **Diaper**: Hold on bottom zone for 0.6 seconds → Feel vibration
- Events appear in history automatically

### Viewing History (Swipe Gesture)
- **Swipe Up from Bottom**: Swipe upward from the bottom of the screen (where the hint bar appears) to reveal today's events
- **Quick Swipe**: Fast swipe up opens the history panel
- **Drag to Open**: Dragging upward gradually reveals the history
- **Click Zones to Close**: Tap on the main zones to close the history panel
- **Delete Events**: Click **×** on any event in the history to remove accidental entries

### Themes
- **7 PM – 7 AM**: Dark mode (black + deep red) for night
- **7 AM – 7 PM**: Bright mode (white + high contrast) for day

## Testing Locally

### Log an event
```bash
curl -X POST https://localhost:5000/api/log \
  -H "Content-Type: application/json" \
  -d '{"event_type":"Milk"}' -k
```

### View today's events
```bash
curl https://localhost:5000/api/events -k
```

### Delete an event
```bash
curl -X DELETE https://localhost:5000/api/events/1 -k
```

## Stop the App
```bash
docker compose down
```

## HTTPS Setup

The container runs on **HTTPS (port 443)** by default with self-signed certificates. For detailed information:

- See `HTTPS_SETUP.md` for complete HTTPS documentation
- Certificate warning on mobile is normal (self-signed) - just tap "Continue"
- HTTP fallback (port 5000) available if HTTPS unavailable
- Valid until March 26, 2027

## Troubleshooting

| Problem | Solution |
|---------|----------|
| Certificate warning on mobile | Normal for self-signed certs. Tap "Continue" or "Accept Risk" to proceed. |
| Can't access HTTPS | Container runs HTTPS on 443 (mapped to host 5000). Verify `docker ps` shows `5000->443/tcp`. |
| Mobile can't access | Verify same WiFi. Check IP with `hostname -I`. Firewall port 443 or 5000 open? |
| No haptic feedback | Check phone vibration settings (Settings → Sound/Haptics) |
| Theme won't change | Check device time is correct. Manual refresh (F5) if needed. |
| Data disappeared | Check `./data/diami.db` exists. Volume mapping in `docker-compose.yml` correct? |

## Full Documentation
See `README.md` for:
- Complete API reference
- Architecture diagrams
- Security considerations
- Development notes
- Future enhancements

---
**For sleep-deprived parents at 2 AM. Keep it simple.** 💤
