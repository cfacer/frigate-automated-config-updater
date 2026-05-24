# frigate-automated-config-updater

Automatically updates Frigate NVR camera configurations when a camera's IP address changes — useful for PTZ or portable cameras that move between networks (e.g., home LAN vs. a travel router with WireGuard).

## How it works

1. Every 3 minutes (configurable), the app pings each IP address listed for each camera.
2. It reads the camera's current RTSP path from Frigate's live config via the HTTP API.
3. If the first reachable IP differs from what Frigate currently has, the app PUTs the updated config back to Frigate.

Frigate will restart the affected camera stream automatically.

## Setup

### 1. Create your config file

```bash
cp config.example.yaml config.yaml
```

Edit `config.yaml`:

```yaml
frigate:
  url: "http://frigate:5000"   # Your Frigate instance URL

cameras:
  - name: "front_yard_ptz"    # Matches the camera name in your Frigate config exactly
    check_ips:
      - "192.168.1.10"        # Home network IP
      - "192.168.2.10"        # Travel router IP

poll_interval_seconds: 180
ping_timeout_seconds: 2
ping_count: 3
```

> **Note:** The IPs in `check_ips` must appear literally in your Frigate camera's `ffmpeg.inputs[].path` values (e.g. `rtsp://192.168.1.10:554/stream`). The app does a substring match and replaces the old IP with the newly reachable one.

### 2. Build and run

```bash
docker compose -f docker-compose.example.yml up -d --build
```

Or build the image directly:

```bash
docker build -t frigate-config-updater .
docker run -d \
  --name frigate-config-updater \
  --restart unless-stopped \
  --network host \
  -v $(pwd)/config.yaml:/config/config.yaml:ro \
  frigate-config-updater
```

### 3. Logs

```bash
docker logs -f frigate-config-updater
```

## Configuration reference

| Key | Default | Description |
|-----|---------|-------------|
| `frigate.url` | — | Base URL of your Frigate instance |
| `frigate.api_key` | `null` | Bearer token if Frigate auth is enabled |
| `cameras[].name` | — | Camera name as defined in Frigate |
| `cameras[].check_ips` | — | Ordered list of IPs to try; first reachable wins |
| `poll_interval_seconds` | `180` | Seconds between checks |
| `ping_timeout_seconds` | `2` | Seconds to wait per ping |
| `ping_count` | `3` | Pings sent before declaring an IP unreachable |

## Environment variables

| Variable | Default | Description |
|----------|---------|-------------|
| `CONFIG_PATH` | `/config/config.yaml` | Path to the config file inside the container |
