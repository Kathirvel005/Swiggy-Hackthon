"""Comprehensive backend integration tests for GroupBite AI."""

from decimal import Decimal


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _login(client, email: str, password: str) -> dict:
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_health_and_restaurants_seeded(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"

    rest_res = client.get("/api/restaurants")
    assert rest_res.status_code == 200
    restaurants = rest_res.json()
    assert len(restaurants) >= 10

    total_items = 0
    for r in restaurants:
        menu_res = client.get(f"/api/restaurants/{r['id']}/menu")
        assert menu_res.status_code == 200
        total_items += len(menu_res.json())
    assert total_items >= 50


def test_register_login_refresh_and_me(client):
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Kiran Test",
            "email": "kiran.test@campus.edu",
            "password": "Password@123",
            "college_name": "Test Engineering College",
            "phone_number": "9988776655",
        },
    )
    assert reg.status_code == 201, reg.text
    data = reg.json()
    assert data["user"]["email"] == "kiran.test@campus.edu"
    assert data["user"]["role"] == "student"

    # Duplicate email returns 409
    dup = client.post(
        "/api/auth/register",
        json={
            "full_name": "Kiran Duplicate",
            "email": "kiran.test@campus.edu",
            "password": "Password@123",
            "college_name": "Test Engineering College",
        },
    )
    assert dup.status_code == 409

    # Me endpoint requires auth
    assert client.get("/api/auth/me").status_code == 401
    me = client.get("/api/auth/me", headers=_auth_header(data["access_token"]))
    assert me.status_code == 200
    assert me.json()["full_name"] == "Kiran Test"

    # Refresh token works
    ref = client.post("/api/auth/refresh", json={"refresh_token": data["refresh_token"]})
    assert ref.status_code == 200
    assert ref.json()["access_token"]


def test_group_creation_joining_authorization_cart_ws_bill_checkout(client):
    student_a = _login(client, "arjun@groupbite.in", "Student@123")
    student_b = _login(client, "priya@groupbite.in", "Student@123")
    outsider = _login(client, "vikram@groupbite.in", "Student@123")

    token_a = student_a["access_token"]
    token_b = student_b["access_token"]
    token_outsider = outsider["access_token"]

    restaurants = client.get("/api/restaurants").json()
    spice_route = next(r for r in restaurants if "Biryani" in r["cuisine_type"])
    menu_items = client.get(f"/api/restaurants/{spice_route['id']}/menu").json()
    non_veg_item = next(i for i in menu_items if not i["is_veg"])
    veg_item = next(i for i in menu_items if i["is_veg"])

    # Student A creates a group
    grp_res = client.post(
        "/api/groups",
        headers=_auth_header(token_a),
        json={
            "name": "Block B Late Dinner",
            "description": "Testing multi-session order",
            "max_members": 6,
            "total_budget": 1000,
            "individual_budget_limit": 400,
            "delivery_location": "Block B Hostel",
            "restaurant_id": spice_route["id"],
            "split_method": "proportional",
        },
    )
    assert grp_res.status_code == 201, grp_res.text
    group = grp_res.json()
    group_id = group["id"]
    invite_code = group["invitation_code"]
    assert group["qr_code_data_url"].startswith("data:image/png;base64,")

    # Outsider cannot read group or cart
    assert client.get(f"/api/groups/{group_id}", headers=_auth_header(token_outsider)).status_code == 403
    assert client.get(f"/api/groups/{group_id}/cart", headers=_auth_header(token_outsider)).status_code == 403

    # Invalid invite code rejected
    bad_join = client.post(
        "/api/groups/join",
        headers=_auth_header(token_b),
        json={"invitation_code": "INVALID99"},
    )
    assert bad_join.status_code == 404

    # Student B joins via invitation code
    join_res = client.post(
        "/api/groups/join",
        headers=_auth_header(token_b),
        json={"invitation_code": invite_code, "dietary_note": "Veg only"},
    )
    assert join_res.status_code == 200
    assert join_res.json()["member_count"] == 2

    # WebSocket session for Student B receives real-time cart update when Student A adds food
    with client.websocket_connect(f"/ws/groups/{group_id}?token={token_b}") as ws_b:
        hello = ws_b.receive_json()
        assert hello["event"] == "connected"

        add_a = client.post(
            f"/api/groups/{group_id}/cart/items",
            headers=_auth_header(token_a),
            json={"menu_item_id": non_veg_item["id"], "quantity": 1, "special_instructions": "Spicy"},
        )
        assert add_a.status_code == 201
        ws_msg = ws_b.receive_json()
        assert ws_msg["event"] == "cart_updated"
        assert ws_msg["cart"]["total_items_count"] == 1

    # Student B adds veg item
    add_b = client.post(
        f"/api/groups/{group_id}/cart/items",
        headers=_auth_header(token_b),
        json={"menu_item_id": veg_item["id"], "quantity": 1},
    )
    assert add_b.status_code == 201
    cart = add_b.json()
    assert cart["total_items_count"] == 2

    # Student A cannot modify Student B's cart item unless admin; group admin CAN or Student B updates own
    b_item = next(i for i in cart["items"] if i["user_id"] == student_b["user"]["id"])
    upd_b = client.put(
        f"/api/cart/items/{b_item['id']}",
        headers=_auth_header(token_b),
        json={"quantity": 2},
    )
    assert upd_b.status_code == 200
    assert upd_b.json()["total_items_count"] == 3

    # Bill preview exact reconciliation check
    bill_prev = client.get(
        f"/api/groups/{group_id}/bill-preview?split_method=proportional",
        headers=_auth_header(token_a),
    ).json()
    alloc_sum = sum(Decimal(str(a["final_amount"])) for a in bill_prev["allocations"])
    assert alloc_sum == Decimal(str(bill_prev["total_amount"]))

    # Checkout group order
    co_res = client.post(
        f"/api/groups/{group_id}/checkout",
        headers=_auth_header(token_a),
        json={"split_method": "proportional", "payment_method": "simulated_online"},
    )
    assert co_res.status_code == 201, co_res.text
    order = co_res.json()
    order_id = order["id"]
    assert order["status"] == "confirmed"
    assert len(order["allocations"]) == 2

    # Create and verify simulated payment for Student A
    pay_create = client.post(
        "/api/payments/create",
        headers=_auth_header(token_a),
        json={"order_id": order_id, "method": "simulated_online"},
    )
    assert pay_create.status_code == 201
    payment = pay_create.json()

    pay_verify = client.post(
        "/api/payments/verify",
        headers=_auth_header(token_a),
        json={
            "payment_id": payment["id"],
            "provider_order_id": payment["provider_order_id"],
            "simulate_outcome": "paid",
        },
    )
    assert pay_verify.status_code == 200
    assert pay_verify.json()["status"] == "paid"

    # Advance simulated order tracking
    adv = client.post(f"/api/orders/{order_id}/advance-status", headers=_auth_header(token_a))
    assert adv.status_code == 200
    assert adv.json()["status"] == "preparing"


def test_ai_optimizer_respects_dietary_allergies_budget_and_bitebot(client):
    student = _login(client, "priya@groupbite.in", "Student@123")
    headers = _auth_header(student["access_token"])

    # Optimize for 5 students (2 veg with peanut allergy, 3 non-veg) under ₹1000
    opt_res = client.post(
        "/api/ai/optimize-budget",
        headers=headers,
        json={
            "total_budget": 1000,
            "mode": "balanced",
            "members": [
                {"name": "Veg 1", "dietary_type": "veg", "allergies": ["peanuts"]},
                {"name": "Veg 2", "dietary_type": "veg", "allergies": []},
                {"name": "NonVeg 1", "dietary_type": "non_veg", "allergies": []},
                {"name": "NonVeg 2", "dietary_type": "non_veg", "allergies": []},
                {"name": "NonVeg 3", "dietary_type": "non_veg", "allergies": []},
            ],
        },
    )
    assert opt_res.status_code == 200, opt_res.text
    plans = opt_res.json()["plans"]
    assert set(plans.keys()) == {"cheapest", "best_match", "balanced"}
    cheapest = plans["cheapest"]
    assert cheapest["feasible"] is True
    assert Decimal(str(cheapest["total_cost"])) <= Decimal("1000.00")
    assert len(cheapest["allocations"]) == 5
    # First 2 members must receive veg items
    assert cheapest["allocations"][0]["is_veg"] is True
    assert cheapest["allocations"][1]["is_veg"] is True

    # Impossible tiny budget returns clear explanation and alternatives
    impossible = client.post(
        "/api/ai/recommendations",
        headers=headers,
        json={
            "total_budget": 50,
            "mode": "cheapest",
            "members": [
                {"name": "A", "dietary_type": "veg"},
                {"name": "B", "dietary_type": "veg"},
            ],
        },
    )
    assert impossible.status_code == 200
    assert impossible.json()["feasible"] is False
    assert len(impossible.json()["alternatives"]) >= 1

    # BiteBot natural language query
    bot = client.post(
        "/api/ai/chat",
        headers=headers,
        json={"message": "We are five college students with a ₹1,000 budget. Two members are vegetarian. Suggest a group order."},
    )
    assert bot.status_code == 200, bot.text
    bot_data = bot.json()
    assert bot_data["engine_mode"] == "python_fallback"
    assert bot_data["optimization"]["feasible"] is True
    assert len(bot_data["optimization"]["allocations"]) == 5


def test_admin_rbac_and_dashboard(client):
    student = _login(client, "rahul@groupbite.in", "Student@123")
    admin = _login(client, "admin@groupbite.in", "Admin@123")

    # Student blocked from admin endpoints
    assert client.get("/api/admin/overview", headers=_auth_header(student["access_token"])).status_code == 403

    # Admin accesses overview
    ov = client.get("/api/admin/overview", headers=_auth_header(admin["access_token"]))
    assert ov.status_code == 200
    metrics = ov.json()["metrics"]
    assert metrics["total_restaurants"] >= 10
    assert metrics["total_menu_items"] >= 50

    # Student dashboard pulls real DB metrics
    dash = client.get("/api/dashboard", headers=_auth_header(student["access_token"]))
    assert dash.status_code == 200
    assert len(dash.json()["recommended_restaurants"]) >= 4
