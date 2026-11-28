"""Extract the assignment's read-only fixture snapshot at build time."""

import csv
from datetime import date, timedelta
from pathlib import Path
import re


def fixture_snapshot(sql_path: Path) -> dict:
    sql = sql_path.read_text(encoding="utf-8-sig")

    def values(table):
        match = re.search(rf"insert into inventory\.{table} values\s*(.*?);", sql, re.S)
        if match is None:
            raise ValueError(f"Missing fixture table: {table}")
        return [
            next(csv.reader([row], quotechar="'", skipinitialspace=True))
            for row in re.findall(r"\(([^()]*)\)", match[1])
        ]

    day, deadline, budget = re.search(
        r"values\s*\(true,next_run,p_scenario,date '([^']+)',date '([^']+)','USD',(\d+),selected_skus\)", sql
    ).groups()
    increments, chairs = (
        [int(value) for value in row.split(",")]
        for row in re.findall(r"array\[(-?\d+(?:,-?\d+){6})\]", sql)
    )
    stock_factor, safety_factor = map(int, re.search(
        r"select sku, (\d+) \* daily_units, (\d+) \* daily_units", sql
    ).groups())
    event_offset, extra = map(int, re.search(r"days_ago = (\d+) then (\d+) else 0", sql).groups())
    start = date.fromisoformat(day)
    products = []
    for sku, name, unit, daily, cap in values("products"):
        daily = int(daily)
        sales = []
        for offset in range(1, 181):
            sale_day = start - timedelta(days=offset)
            weekday = sale_day.weekday()
            if sku == "chairs":
                count = chairs[weekday]
            else:
                count = daily + (0 if sku == "paper" else increments[weekday])
            annotated = sku == "PEN-BLU" and offset == event_offset
            sales.append({"date": sale_day.isoformat(), "quantity": count + (extra if annotated else 0),
                          "annotated": annotated})
        products.append({"sku": sku, "name": name, "unit": unit, "daily": daily, "cap": int(cap),
                         "stock": stock_factor * daily, "safety": safety_factor * daily,
                         "count": len(sales), "total90": sum(sale["quantity"] for sale in sales[:90]),
                         "recent": sales[:7], "event": next((sale for sale in sales if sale["annotated"]), None)})
    suppliers = [
        {"code": code, "name": name, "lead": int(lead), "fee": int(fee), "shipping": int(shipping),
         "free_at": int(free_at), "minimum": int(minimum)}
        for code, name, lead, fee, shipping, free_at, minimum in values("suppliers")
    ]
    tiers = {(supplier, sku): {"threshold": int(minimum), "price": float(price)}
             for supplier, sku, minimum, price in values("price_breaks")}
    offers = [{"supplier": supplier, "sku": sku, "price": float(price), "pack": int(pack),
               "moq": int(moq), "tier": tiers.get((supplier, sku))}
              for supplier, sku, price, pack, moq in values("supplier_products")]
    messages = [{"scenario": scenario, "supplier": supplier, "text": message}
                for scenario, supplier, message in values("supplier_messages")]
    disruption_lead = int(re.search(r"scenario = 'disruption' and v\.code = 'north' then (\d+)", sql)[1])
    return {"day": day, "deadline": deadline, "budget": int(budget), "products": products,
            "suppliers": suppliers, "offers": offers, "messages": messages, "disruption_lead": disruption_lead}
