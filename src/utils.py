from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt


BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
OUTPUT_DIR = BASE_DIR / "outputs"
CHART_DIR = OUTPUT_DIR / "charts"


def create_project_directories():
    """
    Membuat folder utama project jika belum tersedia.
    """
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    CHART_DIR.mkdir(parents=True, exist_ok=True)


def save_dataframe(df: pd.DataFrame, path: Path):
    """
    Menyimpan DataFrame ke CSV.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    print(f"[SAVED] {path}")


def save_chart(filename: str):
    """
    Menyimpan chart ke folder outputs/charts.
    """
    CHART_DIR.mkdir(parents=True, exist_ok=True)
    path = CHART_DIR / filename
    plt.tight_layout()
    plt.savefig(path, dpi=300, bbox_inches="tight")
    print(f"[SAVED] {path}")


def load_clean_data():
    """
    Membaca dataset hasil cleaning.
    """
    clean_path = PROCESSED_DIR / "online_retail_clean.csv"

    if not clean_path.exists():
        raise FileNotFoundError(
            "File online_retail_clean.csv belum ada. "
            "Jalankan dulu: python src/etl_pipeline.py"
        )

    return pd.read_csv(clean_path, parse_dates=["InvoiceDate", "InvoiceMonth", "InvoiceDateOnly"])