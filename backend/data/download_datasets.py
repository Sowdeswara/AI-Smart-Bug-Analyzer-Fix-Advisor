import os
import urllib.request
import zipfile
from pathlib import Path

# Note: In a real environment, you might use the kaggle API directly:
# `kaggle datasets download -d luizgomes/long-lived-bug-prediction`
# Since this script needs to work without Kaggle auth for public testers,
# we provide a placeholder script explaining the process, as Kaggle requires auth to download.

def main():
    print("AI Bug Analyzer Dataset Downloader")
    print("----------------------------------")
    print("The Kaggle dataset 'luizgomes/long-lived-bug-prediction' requires authentication to download.")
    print("Please follow these instructions:")
    print("1. Go to https://www.kaggle.com/datasets/luizgomes/long-lived-bug-prediction")
    print("2. Download the archive.zip file.")
    print("3. Extract the CSV files into 'backend/data/kaggle/'")
    print("4. Run 'python backend/run_pipeline.py --generic backend/data/kaggle/*.csv' to build your local ChromaDB.")
    print("\nIf you have the Kaggle CLI installed and configured, you can run:")
    print("kaggle datasets download -d luizgomes/long-lived-bug-prediction -p backend/data/kaggle --unzip")

if __name__ == "__main__":
    main()
