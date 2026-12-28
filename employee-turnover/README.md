# Employee turnover

[Open the analysis](employee_turnover.ipynb)

This notebook explores overtime, job satisfaction and income in relation to attrition. It compares class-weighted logistic regression and random forest on the same stratified 80/20 split. The preprocessing pipeline fits imputation, scaling and categorical encoding on the training data.

## Run locally

1. From this folder, install the notebook environment with `python -m pip install -r requirements.txt` in a new virtual environment.
2. Place an authorised copy of the IBM HR attrition CSV beside the notebook as `IBMEmployee-Attrition.csv`. The notebook uses the original column names, including `Attrition` (Yes/No), `EmployeeNumber`, `Over18`, `StandardHours`, `OverTime`, `JobSatisfaction` and `MonthlyIncome`.
3. Run `jupyter lab employee_turnover.ipynb` and execute the cells in order.

## Reading the results

Check recall for the “Left” class alongside overall accuracy. The last cell plots a confusion matrix for the model with the higher ROC AUC on the held-out split. Because that split also guides model selection, independent validation would be needed for a final performance estimate.
