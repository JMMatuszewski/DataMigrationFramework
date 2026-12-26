"""Relay launcher shutdown to Streamlit's normal interrupt handler."""

import os
import runpy
import time
from _thread import interrupt_main
from pathlib import Path
from threading import Thread


def watch() -> None:
    control = Path(os.environ["DMF_CONTROL_DIR"])
    while control.is_dir():
        time.sleep(0.25)
    interrupt_main()


if __name__ == "__main__":
    Thread(target=watch, daemon=True).start()
    runpy.run_module("streamlit", run_name="__main__", alter_sys=True)
