import csv
import io
from decimal import Decimal


def parse_work_order_csv(csv_file, job_types, products):
    job_matches = []
    product_matches = []
    raw_lines = []

    # Read the CSV
    decoded = csv_file.read().decode('utf-8-sig')  # utf-8-sig handles Excel BOM
    reader = csv.DictReader(io.StringIO(decoded))

    for row in reader:
        # Get description and quantity from the two columns
        description = row.get('JobType', '').strip()
        qty_raw = row.get('Quantity(m2)', '').strip()

        # Skip blank or zero quantity rows
        if not description:
            continue
        if not qty_raw:
            continue
        try:
            quantity = Decimal(qty_raw)
        except Exception:
            continue
        if quantity <= 0:
            continue

        desc_lower = description.lower()
        matched = False

        # Try job types
        for job_type in job_types:
            jt = job_type.name.lower().strip()
            jt_words = set(jt.split())
            desc_words = set(desc_lower.split())
            if jt in desc_lower or desc_lower in jt or len(jt_words & desc_words) >= 2:
                job_matches.append({
                    "job_type": job_type,
                    "quantity": quantity,
                })
                matched = True
                break

        if matched:
            continue

        # Try products
        for product in products:
            p = product.name.lower().strip()
            p_words = set(p.split())
            desc_words = set(desc_lower.split())
            if p in desc_lower or desc_lower in p or len(p_words & desc_words) >= 2:
                product_matches.append({
                    "product": product,
                    "quantity": quantity,
                    "notes": "",
                })
                matched = True
                break

        if not matched:
            raw_lines.append({
                "description": description,
                "qty": str(quantity),
            })

    return job_matches, product_matches, raw_lines
