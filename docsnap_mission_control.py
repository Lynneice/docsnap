
import os
import json
import uuid
import time
import datetime as dt
from io import BytesIO

import streamlit as st
from PIL import Image
from pyzbar.pyzbar import decode
import qrcode

# -----------------------
# Persistence helpers
# -----------------------
DATA_PATH = os.environ.get("DOCSNAP_TASKS_PATH", "./docsnap_tasks.json")

def load_tasks():
    if os.path.exists(DATA_PATH):
        try:
            with open(DATA_PATH, "r") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def save_tasks(tasks):
    with open(DATA_PATH, "w") as f:
        json.dump(tasks, f, indent=2, default=str)

def generate_task_id():
    return str(uuid.uuid4())

def now_iso():
    return dt.datetime.utcnow().isoformat()

def find_task(tasks, task_id=None, qr_text=None):
    for t in tasks:
        if task_id and t["id"] == task_id:
            return t
        if qr_text and t.get("qr_text") == qr_text:
            return t
    return None

def human_duration(seconds):
    if seconds is None:
        return "-"
    seconds = int(seconds)
    h = seconds // 3600
    m = (seconds % 3600) // 60
    s = seconds % 60
    if h:
        return f"{h}h {m}m {s}s"
    if m:
        return f"{m}m {s}s"
    return f"{s}s"

# -----------------------
# Streamlit App
# -----------------------
st.set_page_config(page_title="DocSnap Mission Control", layout="centered")
st.title("🛰️ DocSnap Mission Control")

st.caption("Generate QR → Start task + timer → SITREP → Scan to complete")

# Ensure session state
if "active_timers" not in st.session_state:
    st.session_state.active_timers = {}  # {task_id: start_epoch}

mode = st.sidebar.radio(
    "Mode",
    ["Task Acquired (new QR)", "Task Initiated (start + timer)", "SITREP (status)", "Mission Accomplished (scan to complete)"],
)

tasks = load_tasks()

# -----------------------
# Mode: Task Acquired
# -----------------------
if mode == "Task Acquired (new QR)":
    st.subheader("🎯 Create a task + QR code")
    col1, col2 = st.columns([2,1], vertical_alignment="center")
    with col1:
        title = st.text_input("Task title", placeholder="e.g., File mail, Scan receipts, Clean sink")
        notes = st.text_area("Notes (optional)", placeholder="Context, links, or short description")
        label = st.text_input("Label / Folder tag (optional)", placeholder="e.g., Finance, Kitchen, School")
        due = st.date_input("Due date (optional)")
    with col2:
        st.info("1) Enter details\n2) Click **Create**\n3) Download/print QR")

    if st.button("Create task + QR"):
        if not title.strip():
            st.warning("Please add a task title.")
        else:
            task_id = generate_task_id()
            qr_text = f"DOCSNAP:{task_id}"
            task = {
                "id": task_id,
                "title": title.strip(),
                "notes": notes.strip(),
                "label": label.strip(),
                "due": str(due) if due else None,
                "status": "open",
                "created_at": now_iso(),
                "started_at": None,
                "completed_at": None,
                "elapsed_seconds": None,
                "qr_text": qr_text,
            }
            tasks.append(task)
            save_tasks(tasks)

            # Generate QR
            qr = qrcode.QRCode(box_size=8, border=2)
            qr.add_data(qr_text)
            qr.make(fit=True)
            # Some qrcode image factories return non-PIL images (e.g., PyPNGImage) which lack .convert;
            # create a PNG in memory and reopen with PIL to get a consistent Image object.
            raw_img = qr.make_image(fill_color="black", back_color="white")
            buf = BytesIO()
            raw_img.save(buf, format="PNG")
            buf.seek(0)
            img = Image.open(buf).convert("RGB")

            # Show + download
            st.success("Task created! Attach this QR to your card/document.")
            st.image(img, caption=f"QR for: {title}", use_column_width=False)
            buf = BytesIO()
            img.save(buf, format="PNG")
            st.download_button("⬇️ Download QR (PNG)", buf.getvalue(), file_name=f"{title.replace(' ','_')}_QR.png", mime="image/png")

            st.code(qr_text, language="text")

# -----------------------
# Mode: Task Initiated
# -----------------------
elif mode == "Task Initiated (start + timer)":
    st.subheader("🚀 Start a task and begin timing")
    open_tasks = [t for t in tasks if t["status"] in ("open", "in_progress")]
    if not open_tasks:
        st.info("No open tasks. Create one in **Task Acquired** first.")
    else:
        options = {f"{t['title']} [{t['label'] or 'No label'}]": t["id"] for t in open_tasks}
        choice = st.selectbox("Choose a task", list(options.keys()))
        task_id = options[choice]
        task = find_task(tasks, task_id=task_id)

        colA, colB = st.columns(2)
        with colA:
            if st.button("Start / Restart Timer"):
                st.session_state.active_timers[task_id] = time.time()
                task["status"] = "in_progress"
                task["started_at"] = task["started_at"] or now_iso()
                save_tasks(tasks)
                st.success("Timer started.")
        with colB:
            if st.button("Pause Timer (store elapsed)"):
                start = st.session_state.active_timers.get(task_id)
                if start:
                    elapsed = time.time() - start
                    task["elapsed_seconds"] = (task.get("elapsed_seconds") or 0) + int(elapsed)
                    del st.session_state.active_timers[task_id]
                    save_tasks(tasks)
                    st.info(f"Paused. Total elapsed = {human_duration(task['elapsed_seconds'])}")
                else:
                    st.warning("No active timer for this task.")

        # Live-ish elapsed display
        start = st.session_state.active_timers.get(task_id)
        base = task.get("elapsed_seconds") or 0
        if start:
            elapsed_now = int(time.time() - start) + base
        else:
            elapsed_now = base

        st.metric("Elapsed (this task)", human_duration(elapsed_now))

        st.caption("Note: Streamlit doesn't run true background jobs; we store start time and compute elapsed whenever you open this page.")

# -----------------------
# Mode: SITREP
# -----------------------
elif mode == "SITREP (status)":
    st.subheader("📋 Status report")
    open_count = sum(1 for t in tasks if t["status"] in ("open", "in_progress"))
    done_count = sum(1 for t in tasks if t["status"] == "done")
    st.write(f"**Open/In-progress:** {open_count}  •  **Completed:** {done_count}")

    # Simple table
    if tasks:
        import pandas as pd
        df = pd.DataFrame([
            {
                "Title": t["title"],
                "Label": t.get("label") or "",
                "Status": t["status"],
                "Due": t.get("due") or "",
                "Elapsed": human_duration(t.get("elapsed_seconds")),
                "Created": t.get("created_at", ""),
                "Started": t.get("started_at", ""),
                "Completed": t.get("completed_at", ""),
                "ID": t["id"],
            } for t in tasks if t["status"] in ("open", "in_progress")
        ])
        st.dataframe(df, use_container_width=True)
    else:
        st.info("No tasks yet.")

# -----------------------
# Mode: Mission Accomplished
# -----------------------
elif mode == "Mission Accomplished (scan to complete)":
    st.subheader("🏁 Scan finished QR to complete task")
    img_file = st.camera_input("Scan QR on the completed card (or upload below)")

    # Fallback: file upload
    up = st.file_uploader("...or upload an image", type=["png", "jpg", "jpeg"])

    target_img = None
    if img_file:
        target_img = Image.open(img_file).convert("RGB")
    elif up:
        target_img = Image.open(up).convert("RGB")

    if target_img:
        st.image(target_img, caption="Scanned image", use_column_width=True)
        decoded = decode(target_img)
        if not decoded:
            st.error("No QR detected. Try again with better lighting/focus.")
        else:
            qr_texts = [obj.data.decode("utf-8") for obj in decoded]
            st.write("Detected:", qr_texts)
            # Assume first QR is the task
            qr_text = qr_texts[0]
            task = find_task(tasks, qr_text=qr_text)
            if not task:
                st.warning("QR not recognized as a known task. (Did you create it in this app?)")
            else:
                st.success(f"Matched task: **{task['title']}**")
                # Close timer if active
                start = st.session_state.active_timers.get(task["id"])
                if start:
                    elapsed = time.time() - start
                    task["elapsed_seconds"] = (task.get("elapsed_seconds") or 0) + int(elapsed)
                    del st.session_state.active_timers[task["id"]]
                # Mark done
                task["status"] = "done"
                task["completed_at"] = now_iso()
                save_tasks(tasks)
                st.balloons()
                st.success(f"Mission accomplished! Total time: {human_duration(task.get('elapsed_seconds'))}")
    else:
        st.info("Use the camera or upload an image to scan the QR.")
