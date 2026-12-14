from datetime import datetime
from uuid import UUID, uuid5

from sqlalchemy import Connection, bindparam, text
from sqlalchemy.dialects.postgresql import JSONB

from shelfpilot_api.domain import Planogram

PRODUCTS = (
    "Tavu Oats",
    "Meru Mint",
    "Berry Seltzer",
    "Ginger Soda",
    "Lemon Tea",
    "Peach Tea",
    "Classic Tonic",
    "Mint Seltzer",
    "Grapefruit Soda",
    "Apple Juice",
    "Mango Nectar",
    "Still Water",
)


def seed_domain(
    db: Connection,
    ids: dict[str, UUID],
    fixture: Planogram,
    observed_at: datetime,
) -> None:
    products = [
        {"id": ids[f"PRODUCT_{index:02d}"], "code": f"SP-{index:02d}", "name": name}
        for index, name in enumerate(PRODUCTS, 1)
    ]
    db.execute(
        text("""
        INSERT INTO products (id,tenant_id,sku_code,name) VALUES (:id,:tenant,:code,:name)
        ON CONFLICT (id) DO NOTHING
    """),
        [product | {"tenant": ids["DEMO_TENANT"]} for product in products],
    )
    db.execute(
        text("""
        INSERT INTO inventory_snapshots (id,store_id,product_id,on_hand,reserved,observed_at,
            source,recorded_by)
        VALUES (:id,:store,:product,16,2,:observed,'synthetic',:manager) ON CONFLICT DO NOTHING
    """),
        [
            {
                "id": uuid5(ids["DEMO_STORE"], str(product["id"])),
                "store": ids["DEMO_STORE"],
                "product": product["id"],
                "observed": observed_at,
                "manager": ids["MANAGER"],
            }
            for product in products
        ],
    )
    for code in ("A1", "A2"):
        shelf = ids[f"SHELF_{code}"]
        version = fixture.id if code == "A1" else uuid5(shelf, "planogram-1")
        db.execute(
            text("""
            INSERT INTO shelves (id,store_id,code,zone) VALUES (:id,:store,:code,'Packaged goods')
            ON CONFLICT (id) DO NOTHING
        """),
            {"id": shelf, "store": ids["DEMO_STORE"], "code": code},
        )
        db.execute(
            text("""
            INSERT INTO planogram_versions (id,shelf_id,version_number,effective_at)
            VALUES (:id,:shelf,1,:at) ON CONFLICT (id) DO NOTHING
        """),
            {"id": version, "shelf": shelf, "at": observed_at},
        )
        db.execute(
            text("""
            INSERT INTO planogram_slots (id,planogram_version_id,row_no,col_no,product_id,
                expected_facings,zone_polygon)
            VALUES (:id,:version,:row_no,:col_no,:product_id,:expected_facings,:zone_polygon)
            ON CONFLICT (id) DO NOTHING
        """).bindparams(bindparam("zone_polygon", type_=JSONB)),
            [
                slot.model_dump(mode="json")
                | {
                    "id": slot.id if code == "A1" else uuid5(shelf, str(slot.id)),
                    "version": version,
                    "product_id": slot.product_id
                    if code == "A1"
                    else ids["PRODUCT_12" if slot.col_no == 0 else "PRODUCT_11"],
                }
                for slot in fixture.slots
            ],
        )
        db.execute(
            text("""
            UPDATE shelves SET current_planogram_version_id=:version
            WHERE id=:shelf AND current_planogram_version_id IS NULL
        """),
            {"shelf": shelf, "version": version},
        )
    db.execute(
        text("""
        INSERT INTO tasks (id,store_id,shelf_id,product_id,quantity)
        VALUES (:id,:store,:shelf,:product,2) ON CONFLICT (id) DO NOTHING
    """),
        {
            "id": ids["HISTORICAL_TASK"],
            "store": ids["DEMO_STORE"],
            "shelf": ids["SHELF_A2"],
            "product": ids["PRODUCT_12"],
        },
    )
