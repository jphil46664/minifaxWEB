import os
import textwrap
from threading import Lock

lock = Lock()

def simulation():
    return os.getenv("FAX_SIMULATION", "1") == "1"

def receipt(sender, message, created):
    lines = ["MINIFAX", "-" * 30, created, "FROM: " + sender, "-" * 30]
    for line in message.splitlines():
        lines.extend(textwrap.wrap(line, 30) or [""])
    return "\n".join(lines + ["-" * 30, "END OF TRANSMISSION", "", "", ""])

def print_message(sender, message, created):
    output = receipt(sender, message, created)
    with lock:
        if simulation():
            print(output, flush=True)
            return "simulated"
        from escpos.printer import Usb
        p = Usb(int(os.environ["FAX_USB_VENDOR"], 16),
                int(os.environ["FAX_USB_PRODUCT"], 16))
        try:
            p.text(output)
        finally:
            p.close()
        return "sent"
