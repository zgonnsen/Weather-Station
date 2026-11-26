#!/usr/bin/env bash
# Set up the weather station on a Raspberry Pi (tested target: Pi Zero W,
# Raspberry Pi OS Bookworm 32-bit).
#
#   ./setup_pi.sh            # web app + LoRa receiver service
#   ./setup_pi.sh --web-only # web app only (no radio attached)
#
# Run it from the repo folder as your normal user (not with sudo); it asks for
# sudo when it needs it. Safe to run again after a git pull.
set -euo pipefail

REPO_DIR="$(cd "$(dirname "$0")" && pwd)"
RUN_USER="$(id -un)"
WITH_RECEIVER=1
[[ "${1:-}" == "--web-only" ]] && WITH_RECEIVER=0

if [[ "$RUN_USER" == "root" ]]; then
  echo "Run this as your normal user, not with sudo." >&2
  exit 1
fi

echo "==> Installing system packages (Flask comes from apt, which is quicker than pip on a Pi Zero)"
sudo apt-get update
sudo apt-get install -y python3-flask python3-venv python3-pip git

echo "==> Installing the web service (user: $RUN_USER, folder: $REPO_DIR/web)"
sudo tee /etc/systemd/system/weather-web.service >/dev/null <<EOF
[Unit]
Description=Weather station web app
After=network-online.target
Wants=network-online.target

[Service]
User=$RUN_USER
WorkingDirectory=$REPO_DIR/web
Environment=WEATHER_DB=$REPO_DIR/web/weather.db
ExecStart=/usr/bin/python3 app.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

if [[ $WITH_RECEIVER -eq 1 ]]; then
  echo "==> Turning on SPI for the RFM9x"
  sudo raspi-config nonint do_spi 0 || echo "   (couldn't run raspi-config; turn on SPI by hand if it is off)"

  echo "==> Creating the receiver's Python environment (this can take several minutes on a Pi Zero)"
  python3 -m venv --system-site-packages "$REPO_DIR/receiver/.venv"
  "$REPO_DIR/receiver/.venv/bin/pip" install -r "$REPO_DIR/receiver/requirements.txt"

  echo "==> Installing the receiver service"
  sudo tee /etc/systemd/system/weather-receiver.service >/dev/null <<EOF
[Unit]
Description=Rainman LoRa weather receiver
After=network-online.target weather-web.service
Wants=network-online.target

[Service]
User=$RUN_USER
WorkingDirectory=$REPO_DIR/receiver
ExecStart=$REPO_DIR/receiver/.venv/bin/python receiver_service.py --url http://localhost:5000/api/readings
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF
  # The service user needs access to SPI and GPIO.
  sudo usermod -aG spi,gpio "$RUN_USER" || true
fi

sudo systemctl daemon-reload
sudo systemctl enable --now weather-web
sudo systemctl restart weather-web
if [[ $WITH_RECEIVER -eq 1 ]]; then
  sudo systemctl enable --now weather-receiver
  sudo systemctl restart weather-receiver
fi

IP="$(hostname -I | awk '{print $1}')"
echo
if [[ $WITH_RECEIVER -eq 1 ]]; then
  echo "If SPI was just turned on, reboot once (sudo reboot) so the receiver can open the radio."
fi
echo "Done. Open http://$IP:5000 or http://$(hostname).local:5000 from a computer on the same network."
echo "Logs:  journalctl -u weather-web -f"
[[ $WITH_RECEIVER -eq 1 ]] && echo "       journalctl -u weather-receiver -f"
exit 0
