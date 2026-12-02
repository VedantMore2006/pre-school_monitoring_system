import os
import warnings

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
warnings.filterwarnings("ignore")

from .pipeline import run_cv_pipeline, run_batch_drive_evaluation, tasks
from .orientation import detect_best_orientation, apply_rotation
from .enhancer import MotionGuidedBackRowEnhancer, apply_clahe_if_dark
from .classifier import PerspectiveRoleClassifier
from .tracker import SeatedDeskAnchorManager, deduplicate_detections, is_wall_drawing_or_chart
from .homography import ClassroomHomography
from .attire_classifier import AttireRoleClassifierPoC, extract_upper_torso_crop
from .behaviour import PeerConsensusBehaviourTracker

__all__ = [
    "run_cv_pipeline",
    "run_batch_drive_evaluation",
    "tasks",
    "detect_best_orientation",
    "apply_rotation",
    "MotionGuidedBackRowEnhancer",
    "apply_clahe_if_dark",
    "PerspectiveRoleClassifier",
    "SeatedDeskAnchorManager",
    "deduplicate_detections",
    "is_wall_drawing_or_chart",
    "AttireRoleClassifierPoC",
    "extract_upper_torso_crop",
    "PeerConsensusBehaviourTracker",
]
