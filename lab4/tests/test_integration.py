"""Bottom-up integration from storage through services to the CLI dispatcher."""

from PIL import Image

from secondhand.application import Application
from secondhand.cli import Client, parser
from secondhand.database import Database


def test_trade_across_modules(tmp_path):
    app = Application(Database(tmp_path / "integration.db"))
    app.bootstrap("admin", "Testing123")
    app.register("seller", "Testing123", "seller")
    app.register("buyer", "Testing123", "buyer")
    admin = app.login("admin", "Testing123")
    seller = app.login("seller", "Testing123")
    buyer = app.login("buyer", "Testing123")
    category = app.category(admin, "books", "category")["id"]
    image = tmp_path / "photo.png"
    Image.new("RGB", (8, 8)).save(image)
    draft = app.save_draft(
        seller,
        dict(
            title="book",
            description="working",
            price="9.99",
            condition="used",
            location="campus",
            category_id=category,
        ),
        "draft",
    )
    item = draft["id"]
    result = app.add_image(seller, item, draft["current_version"], image, "image")
    result = app.item_action(
        seller, item, result["current_version"], "submit", "submit"
    )
    result = app.item_action(
        admin, item, result["current_version"], "approve", "approve"
    )
    client = Client(app)
    client.credential = buyer
    assert client.execute(parser().parse_args(["browse"]))["total"] == 1
    result = client.execute(
        parser().parse_args(["reserve", str(item), str(result["current_version"])])
    )
    reservation = result["id"]
    app.reservation_action(seller, reservation, 1, "confirm", "confirm")
    app.reservation_action(buyer, reservation, 2, "complete", "complete")
    assert (
        app.statistics(admin, "2020-01-01", "2030-12-31")["sales"][0][
            "recorded_amount_cents"
        ]
        == 999
    )
    assert len(app.messages(buyer)) == 3
    assert app.db.check() == []
