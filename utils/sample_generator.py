import os
from datetime import datetime, timedelta
import numpy as np
import pandas as pd


def generate_superstore_data(output_path: str = "sample_data/superstore.csv") -> str:
    """Generate a realistic 1,000-row Superstore sales dataset and save as CSV."""
    parent = os.path.dirname(output_path)
    if parent:
        os.makedirs(parent, exist_ok=True)

    np.random.seed(42)
    num_rows = 1000

    categories = {
        "Technology": {
            "subcategories": ["Phones", "Accessories", "Copiers", "Machines"],
            "margin_range": (0.15, 0.40),
            "price_range": (50.0, 1200.0),
        },
        "Furniture": {
            "subcategories": ["Chairs", "Tables", "Bookcases", "Furnishings"],
            "margin_range": (-0.10, 0.15),
            "price_range": (80.0, 750.0),
        },
        "Office Supplies": {
            "subcategories": ["Binders", "Paper", "Storage", "Art", "Appliances", "Envelopes", "Fasteners"],
            "margin_range": (0.20, 0.50),
            "price_range": (5.0, 150.0),
        },
    }

    cities_by_state = {
        "California": ("Los Angeles", "San Francisco", "San Diego", "San Jose", "West"),
        "New York": ("New York City", "Albany", "Rochester", "Buffalo", "East"),
        "Texas": ("Houston", "Dallas", "Austin", "San Antonio", "Central"),
        "Illinois": ("Chicago", "Aurora", "Naperville", "Rockford", "Central"),
        "Florida": ("Miami", "Orlando", "Tampa", "Jacksonville", "South"),
        "Washington": ("Seattle", "Tacoma", "Spokane", "Bellevue", "West"),
        "Pennsylvania": ("Philadelphia", "Pittsburgh", "Allentown", "Erie", "East"),
        "Ohio": ("Columbus", "Cleveland", "Cincinnati", "Toledo", "Central"),
        "North Carolina": ("Charlotte", "Raleigh", "Greensboro", "Durham", "South"),
        "Michigan": ("Detroit", "Grand Rapids", "Warren", "Lansing", "Central"),
    }

    segments = ["Consumer", "Corporate", "Home Office"]
    ship_modes = ["Standard Class", "Second Class", "First Class", "Same Day"]
    start_date = datetime(2024, 1, 1)

    data = []
    for i in range(1, num_rows + 1):
        order_id = f"CA-2025-{100000 + i}"
        days_offset = int(np.random.randint(0, 900))
        order_date = start_date + timedelta(days=days_offset)

        ship_days = int(np.random.choice([1, 2, 3, 4, 5, 6], p=[0.1, 0.2, 0.4, 0.15, 0.1, 0.05]))
        ship_date = order_date + timedelta(days=ship_days)
        ship_mode = str(np.random.choice(ship_modes, p=[0.6, 0.2, 0.15, 0.05]))

        state = str(np.random.choice(list(cities_by_state.keys())))
        city_info = cities_by_state[state]
        city = str(np.random.choice(city_info[:-1]))
        region = city_info[-1]

        segment = str(np.random.choice(segments, p=[0.5, 0.3, 0.2]))
        cat = str(np.random.choice(list(categories.keys())))
        subcat = str(np.random.choice(categories[cat]["subcategories"]))

        base_price = float(np.random.uniform(*categories[cat]["price_range"]))
        quantity = int(np.random.randint(1, 9))
        discount = float(np.random.choice([0.0, 0.1, 0.2, 0.3, 0.5, 0.7, 0.8], p=[0.5, 0.1, 0.2, 0.1, 0.04, 0.04, 0.02]))

        sales = round(base_price * quantity * (1.0 - discount), 2)
        margin = float(np.random.uniform(*categories[cat]["margin_range"]))
        if discount > 0.2:
            margin -= discount * 0.8
        profit = round(sales * margin, 2)

        product_name = f"{cat} Product {subcat} #{int(np.random.randint(100, 999))}"

        data.append(
            {
                "Order ID": order_id,
                "Order Date": order_date.strftime("%Y-%m-%d"),
                "Ship Date": ship_date.strftime("%Y-%m-%d"),
                "Ship Mode": ship_mode,
                "Segment": segment,
                "State": state,
                "City": city,
                "Region": region,
                "Category": cat,
                "Sub-Category": subcat,
                "Product Name": product_name,
                "Sales": sales,
                "Quantity": quantity,
                "Discount": discount,
                "Profit": profit,
            }
        )

    df = pd.DataFrame(data)
    df.to_csv(output_path, index=False)
    print(f"[+] Sample Superstore dataset generated with {num_rows} rows at '{output_path}'.")
    return output_path


if __name__ == "__main__":
    generate_superstore_data()
