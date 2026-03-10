# Model Training Guide

## Overview
This document covers the machine learning model training workflow.

## Steps
1. Load and clean the dataset using the data pipeline.
2. Split into training and validation sets.
3. Train the model using scikit-learn or TensorFlow.
4. Evaluate model performance on the validation set.
5. Log metrics to MLflow.

## Notes
- Always version your model artifacts.
- Monitor for data drift after deployment.
- The pipeline should feed cleaned data directly to the trainer.
