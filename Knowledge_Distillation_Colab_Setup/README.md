# Knowledge Distillation Colab Setup (`8S -> 8N`)

Auto-labels ~500 classroom frames using **`yolov8s-pose.pt`** (Teacher) and fine-tunes **`yolov8n-pose.pt`** (Student) for 40 epochs on Colab T4 GPU, then exports to OpenVINO `INT8`.

## Run in Google Colab (Single Cell)
```python
%cd /content/pre-school_monitoring_system
!git pull origin main
!pip install -q ultralytics openvino nncf
!python3 Knowledge_Distillation_Colab_Setup/distill_8s_to_8n.py --video-dir "{DRIVE_TEST_DIR}" --epochs 40
```
