# MINIFAX / MODEL 930 — v0.1

A local-network message terminal for a Nokia Lumia 930, Raspberry Pi and USB ESC/POS receipt printer. No phone app or SIM required. Inspired by Ben James's Minifax.

## Quick start on Raspberry Pi (from Mac)

Install Raspberry Pi OS Lite using Raspberry Pi Imager. Enable SSH, set hostname minifax, username fax, Wi-Fi and timezone Europe/Berlin. Back up the SD card before imaging. If you already have a working OS, do not reimage it unnecessarily.

On Mac Terminal:

    ssh fax@minifax.local

On the Pi:

    sudo apt update
    sudo apt install -y git python3-venv usbutils libusb-1.0-0
    git clone https://github.com/jphil46664/minifaxWEB.git
    cd minifaxWEB
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    export FAX_SIMULATION=1
    read -rs -p "Choose a unique access code: " FAX_PIN; echo
    export FAX_PIN
    waitress-serve --listen=0.0.0.0:5000 app:app

Use another SSH window to run hostname -I. Open http://PI_IP:5000 on the Mac and Lumia (replace PI_IP with the actual address). Both must be on the same trusted Wi-Fi. On the Lumia, pin the page to Start if supported. Compose a message with your access code. The receipt appears in the server terminal. Refresh the inbox manually to see new messages; this avoids interrupting reprint forms.

## Optional Mac-only simulation

Clone the repository on your Mac, install Python 3 if necessary, then follow the virtual environment and server commands above (omit apt). Open http://localhost:5000. For the Lumia, use the Mac's LAN IP and allow local incoming connections if prompted.

## Real printer

Use a USB ESC/POS-compatible printer with its own rated power supply. Connect USB (OTG adapter if using Pi Zero), insert paper and run lsusb. Example ID 04b8:0202 is illustrative only.

Create /etc/udev/rules.d/99-minifax.rules using sudo nano:

    SUBSYSTEM=="usb", ATTR{idVendor}=="04b8", ATTR{idProduct}=="0202", MODE="0660", GROUP="plugdev"

Replace both IDs with your actual printer IDs. Then:

    sudo usermod -aG plugdev fax
    sudo udevadm control --reload-rules
    sudo udevadm trigger

Reconnect printer and log out/in. Stop the simulation server with Ctrl+C. Set your access code again if necessary and run:

    export FAX_SIMULATION=0
    export FAX_USB_VENDOR=04b8
    export FAX_USB_PRODUCT=0202
    waitress-serve --listen=0.0.0.0:5000 app:app

Replace IDs. Send a test message. Some printers require endpoint/profile or encoding adjustments. Status "sent" means the USB operation returned, not verified paper output. Failed messages can be reprinted.

## Automatic startup

Assumes user fax and checkout /home/fax/minifaxWEB. Adjust service paths if different. Stop the manual server first.

    sudo install -m 600 /dev/null /etc/minifax.env
    sudo nano /etc/minifax.env

Enter your own values (start in simulation):

    FAX_PIN=replace-with-your-unique-code
    FAX_SIMULATION=1
    FAX_USB_VENDOR=04b8
    FAX_USB_PRODUCT=0202

Do not commit this file. Then:

    sudo cp deployment/minifax.service /etc/systemd/system/
    sudo systemctl daemon-reload
    sudo systemctl enable --now minifax
    sudo systemctl status minifax
    journalctl -u minifax -f

Reserve the Pi IP in your router. After editing configuration, restart with sudo systemctl restart minifax.

## Tests

    python -m unittest discover -s tests -v

## Updates

    git pull
    .venv/bin/pip install -r requirements.txt
    sudo systemctl restart minifax

## Limits and safety

Local trusted LAN only. HTTP is unencrypted and inbox is readable by LAN users. Never port-forward port 5000 or expose this prototype through a public tunnel. Use a separate secured submission service for remote messaging in a future version. PIN protects sending/reprinting, not reading. A shared ten-second cooldown limits paper use; it is not comprehensive abuse protection. Messages persist in local SQLite; simulation receipts also appear in logs. No SMS, remote access, automatic retries, or confirmed printer status in v0.1. Manual refresh is intentional. Old Lumia browser and physical printer compatibility require hardware testing. Inspect the old phone battery for swelling, keep the phone removable and ventilated, and avoid permanent static AMOLED display use.
