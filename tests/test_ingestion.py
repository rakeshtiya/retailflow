"""
Unit Tests for Data Ingestion Module
Demonstrates: pytest, test fixtures, mocking, data validation
"""

import os
import sys
import pytest
import pandas as pd
import numpy as np
from unittest.mock import MagicMock, patch
from datetime import datetime

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.ingestion.generate_data import (
    generate_customers,
    generate_products,
    generate_orders,
    CUSTOMER_SEGMENTS,
    PRODUCT_CATALOG,
)


class TestCustomerGeneration:
    """Test suite for customer data generation."""

    def test_generates_correct_number_of_customers(self):
        df = generate_customers(n=100)
        assert len(df) == 100

    def test_customer_id_format(self):
        df = generate_customers(n=50)
        assert all(df["customer_id"].str.startswith("CUST-"))
        assert df["customer_id"].is_unique

    def test_no_null_required_fields(self):
        df = generate_customers(n=200)
        required_cols = ["customer_id", "first_name", "last_name", "email", "city", "state"]
        for col in required_cols:
            assert df[col].notna().all(), f"Column {col} has null values"

    def test_valid_customer_segments(self):
        df = generate_customers(n=500)
        assert set(df["customer_segment"].unique()).issubset(set(CUSTOMER_SEGMENTS))

    def test_email_format(self):
        df = generate_customers(n=100)
        assert all(df["email"].str.contains("@"))

    def test_registration_date_is_valid(self):
        df = generate_customers(n=100)
        dates = pd.to_datetime(df["registration_date"])
        assert (dates <= pd.Timestamp.now()).all()


class TestProductGeneration:
    """Test suite for product data generation."""

    def test_generates_products(self):
        df = generate_products()
        assert len(df) > 0

    def test_product_id_uniqueness(self):
        df = generate_products()
        assert df["product_id"].is_unique

    def test_all_categories_represented(self):
        df = generate_products()
        expected_categories = set(PRODUCT_CATALOG.keys())
        actual_categories = set(df["category"].unique())
        assert expected_categories == actual_categories

    def test_price_is_positive(self):
        df = generate_products()
        assert (df["unit_price"] > 0).all()
        assert (df["cost_price"] > 0).all()

    def test_cost_less_than_price(self):
        df = generate_products()
        assert (df["cost_price"] < df["unit_price"]).all()


class TestOrderGeneration:
    """Test suite for order data generation."""

    @pytest.fixture
    def sample_data(self):
        customers = generate_customers(n=100)
        products = generate_products()
        return customers, products

    def test_generates_correct_order_count(self, sample_data):
        customers, products = sample_data
        orders, items = generate_orders(customers, products, n_orders=50)
        assert len(orders) == 50

    def test_all_orders_have_items(self, sample_data):
        customers, products = sample_data
        orders, items = generate_orders(customers, products, n_orders=100)
        orders_with_items = set(items["order_id"].unique())
        all_orders = set(orders["order_id"].unique())
        assert all_orders == orders_with_items

    def test_order_total_is_positive(self, sample_data):
        customers, products = sample_data
        orders, items = generate_orders(customers, products, n_orders=100)
        assert (orders["total_amount"] > 0).all()

    def test_discount_not_exceeds_total(self, sample_data):
        customers, products = sample_data
        orders, items = generate_orders(customers, products, n_orders=100)
        assert (orders["discount_amount"] <= orders["total_amount"]).all()

    def test_item_quantity_is_positive(self, sample_data):
        customers, products = sample_data
        orders, items = generate_orders(customers, products, n_orders=100)
        assert (items["quantity"] > 0).all()

    def test_referential_integrity_customers(self, sample_data):
        customers, products = sample_data
        orders, items = generate_orders(customers, products, n_orders=100)
        valid_customers = set(customers["customer_id"])
        order_customers = set(orders["customer_id"])
        assert order_customers.issubset(valid_customers)

    def test_referential_integrity_products(self, sample_data):
        customers, products = sample_data
        orders, items = generate_orders(customers, products, n_orders=100)
        valid_products = set(products["product_id"])
        item_products = set(items["product_id"])
        assert item_products.issubset(valid_products)
