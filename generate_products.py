"""
Create products.json with 500 real fashion product records and matching image URLs.
No pip installs required. Uses Python standard library only.

Source dataset:
https://huggingface.co/datasets/VashuTheGreat2/E-Commerce-Product-Recommendation
Dataset license shown on Hugging Face: MIT.

Run:
    python generate_products.py

The dataset contains real product titles, brands, prices and product image URLs.
Ratings, stock, sizes and detailed descriptions are not supplied by this source;
this script does not invent them.
"""
import csv
import io
import json
import urllib.request
from collections import defaultdict
from pathlib import Path

CSV_URL = (
    "https://huggingface.co/datasets/"
    "VashuTheGreat2/E-Commerce-Product-Recommendation/"
    "resolve/main/data.csv"
)
OUTPUT = Path(__file__).with_name("products.json")
TARGET_COUNT = 500

# Exact navigation labels based on the user's screenshots.
CATEGORY_RULES = [
    ("Women", "Clothing", "Womens-Tops", ["women apparel topwear tops", "women apparel topwear tshirts", "women apparel topwear shirts"]),
    ("Women", "Clothing", "Dresses", ["women apparel dresses", "women apparel dress"]),
    ("Women", "Clothing", "Womens-Pants", ["women apparel bottomwear trousers", "women apparel bottomwear track pants", "women apparel bottomwear leggings"]),
    ("Women", "Clothing", "Womens-Denim", ["women apparel bottomwear jeans"]),
    ("Women", "Clothing", "Womens-Sweaters", ["women apparel topwear sweaters", "women apparel topwear sweatshirts", "women apparel topwear sweater"]),
    ("Women", "Clothing", "Womens-Jackets", ["women apparel topwear jackets", "women apparel topwear jacket"]),
    ("Women", "Clothing", "Womens-Activewear", ["women apparel activewear", "women apparel topwear sports", "women apparel bottomwear sports"]),
    ("Women", "Accessories", "Womens-Watches", ["women accessories watches"]),
    ("Women", "Accessories", "Womens-Wallets", ["women accessories wallets"]),
    ("Women", "Accessories", "Womens-Bags", ["women accessories bags"]),
    ("Women", "Accessories", "Womens-Sunglasses", ["women accessories sunglasses", "women accessories eyewear"]),
    ("Women", "Accessories", "Womens-Hats", ["women accessories hats", "women accessories caps"]),
    ("Women", "Accessories", "Womens-Belts", ["women accessories belts"]),

    ("Men", "Clothing", "Mens-Shirt", ["men apparel topwear shirts", "men apparel topwear tshirts"]),
    ("Men", "Clothing", "Mens-Pants", ["men apparel bottomwear trousers", "men apparel bottomwear track pants", "men apparel bottomwear shorts"]),
    ("Men", "Clothing", "Mens-Sweaters", ["men apparel topwear sweaters", "men apparel topwear sweatshirts", "men apparel topwear sweater"]),
    ("Men", "Clothing", "Mens-Jackets", ["men apparel topwear jackets", "men apparel topwear jacket"]),
    ("Men", "Clothing", "Mens-Activewear", ["men apparel activewear", "men apparel topwear sports", "men apparel bottomwear sports"]),
    ("Men", "Accessories", "Mens-Watches", ["men accessories watches"]),
    ("Men", "Accessories", "Mens-Wallets", ["men accessories wallets"]),
    ("Men", "Accessories", "Mens-Bags", ["men accessories bags"]),
    ("Men", "Accessories", "Mens-Sunglasses", ["men accessories sunglasses", "men accessories eyewear"]),
    ("Men", "Accessories", "Mens-Hats", ["men accessories hats", "men accessories caps"]),
    ("Men", "Accessories", "Mens-Belts", ["men accessories belts"]),

    ("Kids", "Clothing", "Girls", ["girls apparel"]),
    ("Kids", "Clothing", "Boys", ["boys apparel"]),
    ("Kids", "Clothing", "Infants", ["infants apparel", "infant apparel", "baby apparel"]),
    ("Kids", "Clothing", "Kids-Activewear", ["boys apparel activewear", "girls apparel activewear", "kids apparel activewear"]),
    ("Kids", "Accessories", "Kids-Watches", ["boys accessories watches", "girls accessories watches", "kids accessories watches"]),
    ("Kids", "Accessories", "Kids-Footwear", ["boys footwear", "girls footwear", "kids footwear"]),
    ("Kids", "Accessories", "Kids-Bags", ["boys accessories bags", "girls accessories bags", "kids accessories bags"]),
]


def fetch_csv():
    request = urllib.request.Request(
        CSV_URL,
        headers={"User-Agent": "Personal-Ecommerce-Seed-Data/1.0"}
    )
    with urllib.request.urlopen(request, timeout=180) as response:
        return response.read().decode("utf-8-sig")


def text_value(row, *keys):
    for key in keys:
        value = row.get(key)
        if value is not None and str(value).strip():
            return str(value).strip()
    return ""


def classify(row):
    search_text = " ".join([
        text_value(row, "product_search_description"),
        text_value(row, "name"),
        text_value(row, "brand"),
        text_value(row, "usage"),
    ]).lower()

    # Token-based gender checks avoid matching "men" inside the word "women".
    tokens = set(search_text.replace("-", " ").split())
    is_kids = bool(tokens & {"boys", "girls", "kids", "infants", "infant", "baby"})
    is_women = "women" in tokens
    is_men = "men" in tokens

    for department, group, label, phrases in CATEGORY_RULES:
        if department == "Women" and (not is_women or is_kids):
            continue
        if department == "Men" and (not is_men or is_women or is_kids):
            continue
        if department == "Kids" and not is_kids:
            continue

        for phrase in phrases:
            if phrase in search_text:
                return department, group, label
    return None


def as_number(value):
    if value is None or str(value).strip() == "":
        return None
    try:
        return float(str(value).replace(",", "").replace("₹", "").replace("$", ""))
    except ValueError:
        return None


def main():
    print("Downloading fashion product dataset...")
    try:
        csv_text = fetch_csv()
    except Exception as exc:
        raise SystemExit(
            f"Download failed: {exc}\n"
            "Check your internet connection and try again."
        )

    reader = csv.DictReader(io.StringIO(csv_text))
    buckets = defaultdict(list)
    seen_ids = set()

    for row in reader:
        image = text_value(row, "image_url", "image", "img")
        name = text_value(row, "name", "product_name", "title")
        if not image.startswith(("http://", "https://")) or not name:
            continue

        classified = classify(row)
        if not classified:
            continue

        product_id = text_value(row, "id", "product_id", "pid", "sku")
        unique_key = product_id or (name + image)
        if unique_key in seen_ids:
            continue
        seen_ids.add(unique_key)

        department, group, category = classified
        price = as_number(text_value(row, "price"))
        discounted = as_number(text_value(row, "discounted_price"))

        if price is not None and discounted is not None and price > 0:
            discount_pct = round(max(0, (price - discounted) / price * 100), 1)
        else:
            discount_pct = 0

        buckets[(department, group, category)].append({
            "sourceId": product_id or None,
            "title": name,
            "brand": text_value(row, "brand") or None,
            "variant": text_value(row, "variant") or None,
            "price": discounted if discounted is not None else price,
            "originalPrice": price,
            "discountPercentage": discount_pct,
            "currency": "INR",
            "usage": text_value(row, "usage") or None,
            "department": department,
            "categoryGroup": group,
            "category": category,
            "description": text_value(row, "product_search_description") or name,
            "images": [image],
            "thumbnail": image,
            "source": "Hugging Face E-Commerce Product Recommendation dataset",
            "sourceLicense": "MIT (as declared on dataset page)"
        })

    # Select products round-robin across every category that actually has records.
    # This avoids filling a category with unrelated stock images or invented items.
    keys = sorted(buckets.keys())
    selected = []
    positions = {key: 0 for key in keys}

    while len(selected) < TARGET_COUNT:
        added_this_round = False
        for key in keys:
            pos = positions[key]
            if pos < len(buckets[key]):
                selected.append(buckets[key][pos])
                positions[key] += 1
                added_this_round = True
                if len(selected) == TARGET_COUNT:
                    break
        if not added_this_round:
            break

    for index, product in enumerate(selected, start=1):
        product["id"] = index

    OUTPUT.write_text(
        json.dumps(selected, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print(f"\nCreated: {OUTPUT.resolve()}")
    print(f"Products exported: {len(selected)}")
    print("\nProducts by category:")
    for key in keys:
        count = positions[key]
        if count:
            print(f"  {key[0]} / {key[1]} / {key[2]}: {count}")

    missing = [label for _, _, label, _ in CATEGORY_RULES
               if not any(k[2] == label for k in keys)]
    if missing:
        print("\nNo matching source records found for these requested categories:")
        for label in missing:
            print(f"  - {label}")
        print("These were not filled with unrelated or fabricated image URLs.")


if __name__ == "__main__":
    main()
