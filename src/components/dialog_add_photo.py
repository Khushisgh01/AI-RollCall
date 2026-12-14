import streamlit as st

from src.ui.theme import (
    open_image_rgb,
    fingerprint_file,
    show_info,
    show_success,
    show_warning,
)


def _ensure_photo_state():
    """
    Makes sure the photo list and duplicate-tracking list exist.

    How it works: Streamlit reruns wipe local variables, so both lists live on
    session_state and are created once.
    """
    if "attendance_images" not in st.session_state:
        st.session_state.attendance_images = []
    if "attendance_photo_fingerprints" not in st.session_state:
        st.session_state.attendance_photo_fingerprints = []
    if "last_upload_batch_sig" not in st.session_state:
        st.session_state.last_upload_batch_sig = None


def _add_image_from_upload(uploaded_file):
    """
    Adds one camera or file image if it is not already in the list.

    How it works: hashes the file bytes. If that hash is new, the image is
    orientation-fixed, converted to RGB, and appended. Returns True when added.
    """
    _ensure_photo_state()
    fingerprint = fingerprint_file(uploaded_file)
    if fingerprint in st.session_state.attendance_photo_fingerprints:
        return False
    image = open_image_rgb(uploaded_file)
    st.session_state.attendance_images.append(image)
    st.session_state.attendance_photo_fingerprints.append(fingerprint)
    return True


def _on_dismiss_photos():
    """
    Marks the photo dialog as closed when the user clicks X.

    How it works: the parent screen uses show_add_photos_dialog to reopen the
    dialog after a rerun. Clearing the flag stops it from popping open again.
    """
    st.session_state.show_add_photos_dialog = False


@st.dialog("Capture or upload photos", on_dismiss=_on_dismiss_photos)
def add_photos_dialog():
    """
    Collects classroom photos from the camera or the file picker.

    How it works: adding a photo does not call st.rerun(), so the dialog stays
    open for several snapshots. Duplicates (same bytes) are skipped. Done closes
    the dialog and refreshes the gallery on the take-attendance tab.
    """
    _ensure_photo_state()
    st.write("Add classroom photos to scan for attendance")
    show_info(f"Photos added: {len(st.session_state.attendance_images)}")

    if "photo_tab" not in st.session_state:
        st.session_state.photo_tab = "camera"

    t1, t2 = st.columns(2)
    with t1:
        type_camera = "primary" if st.session_state.photo_tab == "camera" else "tertiary"
        if st.button("Camera", type=type_camera, width="stretch"):
            st.session_state.photo_tab = "camera"
    with t2:
        type_upload = "primary" if st.session_state.photo_tab == "upload" else "tertiary"
        if st.button("Upload photos", type=type_upload, width="stretch"):
            st.session_state.photo_tab = "upload"

    if st.session_state.photo_tab == "camera":
        # Same widget key on every rerun so Streamlit does not close the dialog.
        # After a snapshot, clear the preview on the camera widget, then take the next one.
        cam_photo = st.camera_input("Take Snapshot", key="dialog_cam")
        if cam_photo:
            cam_fp = fingerprint_file(cam_photo)
            if st.session_state.get("last_cam_fingerprint") != cam_fp:
                st.session_state.last_cam_fingerprint = cam_fp
                added = _add_image_from_upload(cam_photo)
                if added:
                    show_success("Photo captured. Clear the camera preview to take another snapshot.")
                else:
                    show_warning("That photo is already in the list.")

    if st.session_state.photo_tab == "upload":
        uploaded_files = st.file_uploader(
            "Choose image files",
            type=["jpg", "png", "jpeg"],
            accept_multiple_files=True,
            key="dialog_upload",
        )
        if uploaded_files:
            batch_sig = tuple(fingerprint_file(uploaded) for uploaded in uploaded_files)
            is_new_batch = batch_sig != st.session_state.last_upload_batch_sig
            added_count = 0
            skipped_count = 0
            for uploaded in uploaded_files:
                if _add_image_from_upload(uploaded):
                    added_count += 1
                else:
                    skipped_count += 1
            if is_new_batch:
                st.session_state.last_upload_batch_sig = batch_sig
                if added_count:
                    show_success(f"Added {added_count} photo(s).")
                if skipped_count:
                    show_warning(f"Skipped {skipped_count} duplicate photo(s).")

    st.divider()
    if st.button("Done", type="primary", width="stretch"):
        st.session_state.show_add_photos_dialog = False
        st.rerun()
