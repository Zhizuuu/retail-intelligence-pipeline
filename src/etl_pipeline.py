import sqlite3
from pathlib import Path

import pandas as pd

from utils import (
    BASE_DIR,
    RAW_DIR,
    PROCESSED_DIR,
    OUTPUT_DIR,
    create_project_directories,
    save_dataframe,
)


DATABASE_PATH = BASE_DIR / "retail.db"


def find_raw_dataset() -> Path:
    preferred_file = RAW_DIR / "Online Retail.xlsx"

    if preferred_file.exists():
        return preferred_file

    excel_files = list(RAW_DIR.glob("*.xlsx"))
    csv_files = list(RAW_DIR.glob("*.csv"))

    if excel_files:
        return excel_files[0]

    if csv_files:
        return csv_files[0]

    raise FileNotFoundError(
        "Dataset belum ditemukan. Letakkan file Online Retail.xlsx "
        "di folder data/raw terlebih dahulu."
    )


def load_raw_data(file_path: Path) -> pd.DataFrame:
    print(f"[INFO] Loading dataset from: {file_path}")

    if file_path.suffix.lower() == ".xlsx":
        df = pd.read_excel(file_path)
    elif file_path.suffix.lower() == ".csv":
        df = pd.read_csv(file_path)
    else:
        raise ValueError("Format file tidak didukung. Gunakan .xlsx atau .csv")

    print(f"[INFO] Raw data shape: {df.shape}")
    return df


def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    required_columns = [
        "InvoiceNo",
        "StockCode",
        "Description",
        "Quantity",
        "InvoiceDate",
        "UnitPrice",
        "CustomerID",
        "Country",
    ]

    missing_columns = [col for col in required_columns if col not in df.columns]

    if missing_columns:
        raise ValueError(f"Kolom berikut tidak ditemukan: {missing_columns}")

    df = df.drop_duplicates()
    df = df.dropna(subset=["CustomerID"])

    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"], errors="coerce")
    df = df.dropna(subset=["InvoiceDate"])

    df = df[df["Quantity"] > 0]
    df = df[df["UnitPrice"] > 0]

    df["InvoiceNo"] = df["InvoiceNo"].astype(str)
    df = df[~df["InvoiceNo"].str.startswith("C")]

    df["Description"] = df["Description"].fillna("Unknown Product")
    df["Description"] = df["Description"].astype(str).str.strip()

    df["CustomerID"] = df["CustomerID"].astype(int).astype(str)

    df["TotalPrice"] = df["Quantity"] * df["UnitPrice"]
    df["InvoiceMonth"] = df["InvoiceDate"].dt.to_period("M").dt.to_timestamp()
    df["InvoiceDateOnly"] = pd.to_datetime(df["InvoiceDate"].dt.date)

    print(f"[INFO] Clean data shape: {df.shape}")
    return df


def create_sales_by_month(df: pd.DataFrame) -> pd.DataFrame:
    return (
        df.groupby("InvoiceMonth")
        .agg(
            TotalRevenue=("TotalPrice", "sum"),
            TotalOrders=("InvoiceNo", "nunique"),
            TotalQuantity=("Quantity", "sum"),
            UniqueCustomers=("CustomerID", "nunique"),
        )
        .reset_index()
        .sort_values("InvoiceMonth")
    )


def create_sales_by_country(df: pd.DataFrame) -> pd.DataFrame:
    return (
        df.groupby("Country")
        .agg(
            TotalRevenue=("TotalPrice", "sum"),
            TotalOrders=("InvoiceNo", "nunique"),
            TotalQuantity=("Quantity", "sum"),
            UniqueCustomers=("CustomerID", "nunique"),
        )
        .reset_index()
        .sort_values("TotalRevenue", ascending=False)
    )


def create_top_products(df: pd.DataFrame) -> pd.DataFrame:
    return (
        df.groupby(["StockCode", "Description"])
        .agg(
            TotalRevenue=("TotalPrice", "sum"),
            TotalQuantity=("Quantity", "sum"),
            TotalOrders=("InvoiceNo", "nunique"),
        )
        .reset_index()
        .sort_values("TotalRevenue", ascending=False)
    )


def create_customer_rfm(df: pd.DataFrame) -> pd.DataFrame:
    reference_date = df["InvoiceDate"].max() + pd.Timedelta(days=1)

    customer_rfm = (
        df.groupby("CustomerID")
        .agg(
            LastPurchaseDate=("InvoiceDate", "max"),
            Frequency=("InvoiceNo", "nunique"),
            Monetary=("TotalPrice", "sum"),
        )
        .reset_index()
    )

    customer_rfm["Recency"] = (
        reference_date - customer_rfm["LastPurchaseDate"]
    ).dt.days

    customer_rfm = customer_rfm[
        ["CustomerID", "Recency", "Frequency", "Monetary", "LastPurchaseDate"]
    ]

    return customer_rfm.sort_values("Monetary", ascending=False)


def save_to_sqlite(
    clean_df: pd.DataFrame,
    sales_by_month: pd.DataFrame,
    sales_by_country: pd.DataFrame,
    top_products: pd.DataFrame,
    customer_rfm: pd.DataFrame,
):
    conn = sqlite3.connect(DATABASE_PATH)

    clean_df.to_sql("transactions", conn, if_exists="replace", index=False)
    sales_by_month.to_sql("sales_by_month", conn, if_exists="replace", index=False)
    sales_by_country.to_sql("sales_by_country", conn, if_exists="replace", index=False)
    top_products.to_sql("top_products", conn, if_exists="replace", index=False)
    customer_rfm.to_sql("customer_rfm", conn, if_exists="replace", index=False)

    conn.close()

    print(f"[SAVED] SQLite database: {DATABASE_PATH}")


def main():
    create_project_directories()

    raw_path = find_raw_dataset()
    raw_df = load_raw_data(raw_path)

    clean_df = clean_data(raw_df)

    sales_by_month = create_sales_by_month(clean_df)
    sales_by_country = create_sales_by_country(clean_df)
    top_products = create_top_products(clean_df)
    customer_rfm = create_customer_rfm(clean_df)

    save_dataframe(clean_df, PROCESSED_DIR / "online_retail_clean.csv")
    save_dataframe(sales_by_month, PROCESSED_DIR / "sales_by_month.csv")
    save_dataframe(sales_by_country, PROCESSED_DIR / "sales_by_country.csv")
    save_dataframe(top_products, PROCESSED_DIR / "top_products.csv")
    save_dataframe(customer_rfm, OUTPUT_DIR / "customer_rfm.csv")

    save_to_sqlite(
        clean_df=clean_df,
        sales_by_month=sales_by_month,
        sales_by_country=sales_by_country,
        top_products=top_products,
        customer_rfm=customer_rfm,
    )

    print("\n[FINISHED] ETL pipeline berhasil dijalankan.")


if __name__ == "__main__":
    main()