import streamlit,  pandas 
import streamlit.web.cli as stcli
import os, sys, qrcode,json, uuid, time, datetime as dt
from io import BytesIO
from PIL import Image
from pyzbar.pyzbar import decode




def resolve_path(path):
    script_dir = os.path.dirname(os.path.abspath(__file__))
    resolved_path = os.path.abspath(os.path.join(script_dir, path))
    return resolved_path


if __name__ == "__main__":
    sys.argv = [
        "streamlit",
        "run",
        resolve_path("docsnap_mission_control.py"),
        "--global.developmentMode=false",
    ]
    sys.exit(stcli.main())