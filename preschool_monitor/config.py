import os

BASE_DIR = "/content/preschool_monitor" if os.path.exists("/content") else os.getcwd()
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
OUTPUT_DIR = os.path.join(BASE_DIR, "outputs")
BYTETRACK_CONFIG_PATH = os.path.join(BASE_DIR, "preschool_bytetrack.yaml")


def ensure_bytetrack_config() -> str:
    """Write the calibrated ByteTrack YAML config and return its path."""
    os.makedirs(BASE_DIR, exist_ok=True)
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    with open(BYTETRACK_CONFIG_PATH, "w") as f:
        f.write(
            "tracker_type: botsort\n"
            "track_high_thresh: 0.15\n"
            "track_low_thresh: 0.05\n"
            "new_track_thresh: 0.18\n"
            "track_buffer: 90\n"
            "match_thresh: 0.78\n"
            "fuse_score: True\n"
            "gmc_method: sparseOptFlow\n"
            "proximity_thresh: 0.5\n"
            "appearance_thresh: 0.25\n"
            "with_reid: True\n"
            "model: auto\n"
        )
    return BYTETRACK_CONFIG_PATH
