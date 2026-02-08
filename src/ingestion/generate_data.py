"""
Synthetic E-Commerce Data Generator
Demonstrates: Python, Pandas, Data Modeling, Faker, Batch Processing

Generates realistic e-commerce data for the RetailFlow pipeline:
- Customers with demographics and segments
- Products across categories with pricing
- Orders with line items, discounts, and shipping
"""

import os
import uuid
from datetime import datetime, timedelta
from typing import Optional

import numpy as np
import pandas as pd
from faker import Faker

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from src.utils.config import setup_logging

fake = Faker()
Faker.seed(42)
np.random.seed(42)

logger = setup_logging("data_generator")

# ============================================================
# Product Catalog Configuration
# ============================================================
PRODUCT_CATALOG = {
    "Electronics": {
        "Smartphones": ["iPhone Pro", "Galaxy Ultra", "Pixel Pro", "OnePlus Nord"],
        "Laptops": ["MacBook Air", "ThinkPad X1", "Dell XPS", "Surface Laptop"],
        "Accessories": ["AirPods Pro", "USB-C Hub", "Wireless Mouse", "Webcam HD"],
    },
    "Clothing": {
        "Men": ["Cotton T-Shirt", "Slim Fit Jeans", "Running Shoes", "Winter Jacket"],
        "Women": ["Summer Dress", "Yoga Pants", "Sneakers", "Wool Coat"],
        "Kids": ["Graphic Tee", "Cargo Shorts", "Rain Boots", "Puffer Jacket"],
    },
    "Home & Kitchen": {
        "Kitchen": ["Coffee Maker", "Air Fryer", "Knife Set", "Blender Pro"],
        "Bedroom": ["Memory Pillow", "Sheet Set", "Bedside Lamp", "Alarm Clock"],
        "Living Room": ["Throw Blanket", "Candle Set", "Wall Art", "Floor Lamp"],
    },
    "Books": {
        "Fiction": ["Mystery Novel", "Sci-Fi Saga", "Romance Bestseller", "Thriller"],
        "Non-Fiction": ["Business Guide", "Self-Help Book", "Cooking Bible", "History"],
        "Education": ["Python Handbook", "Data Science", "Math Textbook", "Language"],
    },
}

PRICE_RANGES = {
    "Electronics": (29.99, 1299.99),
    "Clothing": (14.99, 249.99),
    "Home & Kitchen": (9.99, 399.99),
    "Books": (7.99, 59.99),
}

CUSTOMER_SEGMENTS = ["Premium", "Regular", "New", "At-Risk", "Churned"]
SHIPPING_METHODS = ["Standard", "Express", "Overnight", "Free Shipping"]
PAYMENT_METHODS = ["Credit Card", "Debit Card", "PayPal", "Apple Pay", "Bank Transfer"]
ORDER_STATUSES = ["Completed", "Shipped", "Processing", "Cancelled", "Returned"]


def generate_customers(n: int = 5000) -> pd.DataFrame:
    """Generate synthetic customer data with realistic distributions."""
    logger.info(f"Generating {n} customer records...")

    customers = []
    for i in range(n):
        reg_date = fake.date_between(start_date="-3y", end_date="today")
        segment_weights = [0.15, 0.45, 0.20, 0.12, 0.08]
        segment = np.random.choice(CUSTOMER_SEGMENTS, p=segment_weights)

        customers.append({
            "customer_id": f"CUST-{i+1:06d}",
            "first_name": fake.first_name(),
            "last_name": fake.last_name(),
            "email": fake.email(),
            "phone": fake.phone_number(),
            "address": fake.street_address(),
            "city": fake.city(),
            "state": fake.state_abbr(),
            "zip_code": fake.zipcode(),
            "country": "US",
            "registration_date": reg_date.isoformat(),
            "customer_segment": segment,
        })

    df = pd.DataFrame(customers)
    logger.info(f"Generated {len(df)} customers across {df['customer_segment'].nunique()} segments")
    return df


def generate_products(n_per_subcategory: int = 4) -> pd.DataFrame:
    """Generate product catalog with categories and pricing."""
    logger.info("Generating product catalog...")

    products = []
    product_counter = 0

    for category, subcategories in PRODUCT_CATALOG.items():
        price_min, price_max = PRICE_RANGES[category]

        for subcategory, product_names in subcategories.items():
            for name in product_names[:n_per_subcategory]:
                product_counter += 1
                unit_price = round(np.random.uniform(price_min, price_max), 2)
                cost_price = round(unit_price * np.random.uniform(0.3, 0.7), 2)

                products.append({
                    "product_id": f"PROD-{product_counter:05d}",
                    "product_name": name,
                    "category": category,
                    "sub_category": subcategory,
                    "brand": fake.company()[:30],
                    "unit_price": unit_price,
                    "cost_price": cost_price,
                    "weight_kg": round(np.random.uniform(0.1, 15.0), 2),
                    "supplier_id": f"SUP-{np.random.randint(1, 50):04d}",
                    "is_active": np.random.choice(["true", "false"], p=[0.9, 0.1]),
                    "created_date": fake.date_between(start_date="-2y", end_date="-6m").isoformat(),
                })

    df = pd.DataFrame(products)
    logger.info(f"Generated {len(df)} products across {df['category'].nunique()} categories")
    return df


def generate_orders(
    customers_df: pd.DataFrame,
    products_df: pd.DataFrame,
    n_orders: int = 25000,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Generate orders and order items with realistic patterns.
    Includes seasonality, customer segment behavior, and product popularity.
    """
    logger.info(f"Generating {n_orders} orders with line items...")

    if start_date is None:
        start_date = datetime.now() - timedelta(days=365)
    elif isinstance(start_date, str):
        start_date = datetime.strptime(start_date, "%Y-%m-%d")
    if end_date is None:
        end_date = datetime.now()
    elif isinstance(end_date, str):
        end_date = datetime.strptime(end_date, "%Y-%m-%d")

    customer_ids = customers_df["customer_id"].tolist()
    product_ids = products_df["product_id"].tolist()
    product_prices = dict(zip(products_df["product_id"], products_df["unit_price"]))

    # Premium customers order more frequently
    segment_map = dict(zip(customers_df["customer_id"], customers_df["customer_segment"]))
    segment_weight = {"Premium": 3.0, "Regular": 2.0, "New": 1.5, "At-Risk": 0.7, "Churned": 0.2}
    customer_weights = np.array([segment_weight.get(segment_map.get(c, "Regular"), 1.0) for c in customer_ids])
    customer_weights /= customer_weights.sum()

    orders = []
    order_items = []
    item_counter = 0

    for i in range(n_orders):
        order_id = f"ORD-{i+1:07d}"
        customer_id = np.random.choice(customer_ids, p=customer_weights)

        # Seasonal order date distribution (more orders in Nov-Dec)
        order_date = fake.date_between(start_date=start_date, end_date=end_date)
        month = order_date.month
        if month in [11, 12]:  # Holiday season boost
            if np.random.random() < 0.3:
                order_date = order_date.replace(month=np.random.choice([11, 12]))

        # Shipping timeline
        ship_days = int(np.random.choice([1, 2, 3, 5, 7], p=[0.1, 0.3, 0.3, 0.2, 0.1]))
        ship_date = order_date + timedelta(days=ship_days)
        delivery_date = ship_date + timedelta(days=int(np.random.randint(1, 5)))

        status = np.random.choice(
            ORDER_STATUSES,
            p=[0.70, 0.12, 0.08, 0.06, 0.04],
        )

        # Generate 1-5 line items per order
        n_items = np.random.choice([1, 2, 3, 4, 5], p=[0.35, 0.30, 0.20, 0.10, 0.05])
        order_products = np.random.choice(product_ids, size=n_items, replace=False)

        order_total = 0
        discount_total = 0

        for prod_id in order_products:
            item_counter += 1
            quantity = np.random.choice([1, 2, 3, 4], p=[0.55, 0.25, 0.15, 0.05])
            unit_price = float(product_prices[prod_id])
            discount_pct = np.random.choice([0, 5, 10, 15, 20, 25], p=[0.50, 0.15, 0.15, 0.10, 0.07, 0.03])
            line_total = round(quantity * unit_price * (1 - discount_pct / 100), 2)

            order_items.append({
                "order_item_id": f"ITEM-{item_counter:08d}",
                "order_id": order_id,
                "product_id": prod_id,
                "quantity": quantity,
                "unit_price": unit_price,
                "discount_pct": discount_pct,
                "line_total": line_total,
            })

            order_total += line_total
            discount_total += round(quantity * unit_price * discount_pct / 100, 2)

        shipping_cost = round(np.random.choice([0, 5.99, 9.99, 14.99, 24.99], p=[0.30, 0.25, 0.25, 0.15, 0.05]), 2)

        orders.append({
            "order_id": order_id,
            "customer_id": customer_id,
            "order_date": order_date.isoformat(),
            "ship_date": ship_date.isoformat() if status != "Cancelled" else None,
            "delivery_date": delivery_date.isoformat() if status == "Completed" else None,
            "status": status,
            "shipping_method": np.random.choice(SHIPPING_METHODS, p=[0.40, 0.30, 0.10, 0.20]),
            "payment_method": np.random.choice(PAYMENT_METHODS, p=[0.35, 0.25, 0.20, 0.12, 0.08]),
            "total_amount": round(order_total + shipping_cost, 2),
            "discount_amount": discount_total,
            "shipping_cost": shipping_cost,
        })

    orders_df = pd.DataFrame(orders)
    items_df = pd.DataFrame(order_items)

    logger.info(
        f"Generated {len(orders_df)} orders with {len(items_df)} line items | "
        f"Revenue: ${orders_df['total_amount'].sum():,.2f}"
    )
    return orders_df, items_df


def save_to_csv(df: pd.DataFrame, filename: str, output_dir: str) -> str:
    """Save DataFrame to CSV in the raw data directory."""
    os.makedirs(output_dir, exist_ok=True)
    filepath = os.path.join(output_dir, filename)
    df.to_csv(filepath, index=False)
    logger.info(f"Saved {len(df)} records to {filepath}")
    return filepath


def run_data_generation(output_dir: str = "data/raw", n_customers: int = 5000, n_orders: int = 25000):
    """Main entry point for data generation."""
    logger.info("=" * 60)
    logger.info("Starting RetailFlow data generation")
    logger.info("=" * 60)

    # Generate datasets
    customers_df = generate_customers(n_customers)
    products_df = generate_products()
    orders_df, items_df = generate_orders(customers_df, products_df, n_orders)

    # Save to CSV (simulating raw data landing)
    save_to_csv(customers_df, "customers.csv", output_dir)
    save_to_csv(products_df, "products.csv", output_dir)
    save_to_csv(orders_df, "orders.csv", output_dir)
    save_to_csv(items_df, "order_items.csv", output_dir)

    logger.info("=" * 60)
    logger.info("Data generation complete!")
    logger.info(f"  Customers: {len(customers_df):,}")
    logger.info(f"  Products:  {len(products_df):,}")
    logger.info(f"  Orders:    {len(orders_df):,}")
    logger.info(f"  Items:     {len(items_df):,}")
    logger.info("=" * 60)

    return {
        "customers": customers_df,
        "products": products_df,
        "orders": orders_df,
        "order_items": items_df,
    }


if __name__ == "__main__":
    run_data_generation()
