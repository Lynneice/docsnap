import qrcode
import os

# --- Configuration ---
# The data for your "Start Task" and "Done Task" QR codes.
# We'll use a test webhook URL for the "done" action.
# You can create your own at https://webhook.site/
TASKS = {
    "check_email": {
        "start_url": "https://mail.google.com",
        "done_url": "https://webhook.site/#!/a1b2c3d4-e5f6-7890-gh12-i3j4k5l6m7n8/0c8a6a3b-7b6c-4d5e-8f9a-0b1c2d3e4f5a/1"
    },
    "write_report": {
        "start_url": "https://notion.so/your-report-page",
        "done_url": "https://webhook.site/your-done-webhook-for-report"
    }
}

# --- QR Code Generation ---
def create_qr_code(data, filename):
    """Generates and saves a QR code image."""
    if not os.path.exists('qrcodes'):
        os.makedirs('qrcodes')
    
    img = qrcode.make(data)
    filepath = os.path.join('qrcodes', filename)
    img.save(filepath)
    print(f"Successfully created {filepath}")

if __name__ == "__main__":
    for task_name, urls in TASKS.items():
        # Create the "start" QR code
        create_qr_code(urls["start_url"], f"{task_name}_start.png")
        
        # Create the "done" QR code
        create_qr_code(urls["done_url"], f"{task_name}_done.png")

    print("\nQR code generation complete. Find them in the 'qrcodes' folder.")