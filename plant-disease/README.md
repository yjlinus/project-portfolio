# Plant disease classification

[Open the research notebook](mobilenet_yolov9.ipynb)

This notebook comes from a team study on leaf disease classification. My contributions included dataset collection, cleaning and preprocessing in Roboflow, automated annotation and training selected models.

The notebook trains a MobileNetV2 baseline on full images. The second approach uses YOLOv9 to locate leaf regions, crops those regions and trains a MobileNetV2 classifier on the crops.

## Run the experiment

Use a fresh Python 3.12 environment. Install the dependencies with `python -m pip install -r requirements.txt` and launch `jupyter lab mobilenet_yolov9.ipynb` in this directory. The notebook starts with restricted checkpoint loading enabled. Run the setup cells before importing Ultralytics.

Two inputs must be supplied separately.

- A trusted `yolov9_best.pt` detector checkpoint compatible with Ultralytics.
- `PlantVillage-2.zip` or an extracted `PlantVillage-2` folder. Include `data.yaml` with class names and the three splits `train`, `valid` and `test`. Each split needs `images` and `labels` folders with matching base names. Use one labelled leaf per image. The conversion step assigns each full image to the classes in its annotation file.

The notebook can also prompt for the files in Google Colab. Keras downloads the MobileNetV2 ImageNet weights on the first run. Use a clean working directory. Running the training cells saves or replaces `mobilenet_baseline.keras` and `hybrid_mobilenet_model.keras` there.

## Interpreting the comparison

Check the saved and skipped counts for every split. Images without usable detections are excluded from the crop classifier. If any are skipped, the full-image and crop scores may refer to different test sets.

## Execution check

A small CPU run used the saved detector and 24 [PlantVillage apple images](https://github.com/spMohanty/PlantVillage-Dataset/tree/master/raw/color), with folder labels converted to whole-image annotations for the test. It used two classes, 12 training images, 6 validation images and 6 test images. This checks execution only. The original 14-class training archive and split are required to reproduce the research results.
