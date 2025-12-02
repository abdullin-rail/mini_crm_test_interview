from datetime import date
import random
import string

import pytest
from httpx import AsyncClient


@pytest.mark.anyio
async def test_full_flow(client: AsyncClient):
    random_domain = ''.join(random.choices(string.ascii_letters + string.digits, k=10))
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": f"owner@{random_domain}.com",
            "password": "StrongPassword123",
            "name": "Alice Owner",
            "organization_name": "Acme Inc",
        },
    )
    print("check_resp", resp.text)
    assert resp.status_code == 201
    tokens = resp.json()
    access_token = tokens["access_token"]

    headers = {
        "Authorization": f"Bearer {access_token}",
        "X-Organization-Id": "1",
    }

    resp = await client.get("/api/v1/organizations/me", headers=headers)
    assert resp.status_code == 200
    orgs = resp.json()
    assert len(orgs) == 1
    org_id = orgs[0]["id"]

    headers["X-Organization-Id"] = str(org_id)

    resp = await client.post(
        "/api/v1/contacts",
        headers=headers,
        json={
            "name": "John Doe",
            "email": "john.doe@example.com",
            "phone": "+123456789",
        },
    )
    assert resp.status_code == 201
    contact = resp.json()

    resp = await client.post(
        "/api/v1/deals",
        headers=headers,
        json={
            "contact_id": contact["id"],
            "title": "Website redesign",
            "amount": 10000.0,
            "currency": "EUR",
        },
    )
    assert resp.status_code == 201
    deal = resp.json()

    resp = await client.post(
        "/api/v1/tasks",
        headers=headers,
        json={
            "deal_id": deal["id"],
            "title": "Call client",
            "description": "Discuss proposal details",
            "due_date": date.today().isoformat(),
        },
    )
    assert resp.status_code == 201

    resp = await client.get("/api/v1/analytics/deals/summary", headers=headers)
    assert resp.status_code == 200

    resp = await client.get("/api/v1/analytics/deals/funnel", headers=headers)
    assert resp.status_code == 200
