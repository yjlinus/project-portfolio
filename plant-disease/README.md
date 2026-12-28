# Plant disease classification

[Open the research notebook](mobilenet_yolov9.ipynb)

This notebook comes from a team study on leaf disease classification. My contributions included dataset collection, cleaning and preprocessing in Roboflow, automated annotation and training selected models.

The notebook trains a MobileNetV2 baseline on full images. The second approach uses YOLOv9 to locate leaf regions, crops those regions and trains a MobileNetV2 classifier on the crops.

## Inputs and setup

The notebook assumes Google Colab and uses paths under `/content`. The original dataset and detector weights are required for an end-to-end run.

- `PlantVillage-2.zip` must extract to a `PlantVillage-2` directory with `data.yaml` and `train`, `valid` and `test` splits. Each split needs `images` and YOLO-format `labels`.
- `yolov9_best.pt` must be a compatible detector checkpoint from a trusted source.

Review the setup cells before execution. They clone the [YOLOv9 repository](https://github.com/WongKinYiu/yolov9), install dependencies and modify a checkpoint-loading setting to allow full object loading. Only use trusted weights and a disposable runtime. Avoid running that compatibility patch unless the original training environment requires it.

## Evaluation

The notebook reports accuracy and macro precision, recall and F1. The cropping stage skips unreadable files and images without a usable detection. Check the saved and skipped counts for each split before comparing scores because the baseline and hybrid models may see different samples.
