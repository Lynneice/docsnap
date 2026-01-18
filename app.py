import streamlit as st
from PIL import Image
from pyzbar.pyzbar import decode
import webbrowser





st.set_page_config(page_title="DocSnap", layout="centered")
st.title("📷 DocSnap Scanner")
st.markdown("Hold a QR code up to the camera.")

# Use Streamlit's camera input widget
img_file_buffer = st.camera_input("Scan Card")

if img_file_buffer is not None:
    # To read image file buffer with PIL:
    image = Image.open(img_file_buffer).convert('L') # Convert to grayscale for better detection

    st.image(image, caption="Scanned Image", use_column_width=True)

    # --- QR Code Detection ---
    st.subheader("🔍 Detected QR Code")
    decoded_objs = decode(image)

    if decoded_objs:
        for obj in decoded_objs:
            qr_data = obj.data.decode("utf-8")
            st.success(f"QR Code found! Data: {qr_data}")

            # Provide a button to action the URL
            if st.button(f"Open Link in Browser"):
                webbrowser.open_new_tab(qr_data)
                st.info(f"Opened {qr_data} in a new tab.")
    else:
        st.warning("No QR code found in the image. Please try again.")