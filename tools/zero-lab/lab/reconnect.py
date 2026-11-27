"""Reconnect check for a running session: the GM bot kicks ZeroWizard while the
servers stay up, and AutoLogin must bring the client back to the map."""
import time
import config
from bots import Bot


def map_entries():
    return config.AUTOLOGIN_LOG.read_text("utf8", "replace").count("map mode reached")


def main():
    before = map_entries()
    gm = Bot("gm", "kick")
    try:
        gm.wait_in_game()
        print("kick at", time.strftime("%H:%M:%S"), flush=True)
        gm.send("c @kick ZeroWizard", wait=3)
    finally:
        gm.stop()
    end = time.time() + 150
    while time.time() < end and map_entries() <= before:
        time.sleep(1)
    print("back on the map:", map_entries() > before, "at", time.strftime("%H:%M:%S"))


if __name__ == "__main__":
    main()
