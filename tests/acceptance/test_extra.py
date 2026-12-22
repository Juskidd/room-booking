import asyncio

import pytest

from .conftest import idem

pytestmark = pytest.mark.asyncio


async def test_wrong_password(anon):
    response = await anon.post(
        "/auth/token", json={"username": "alice", "password": "wrong"}
    )
    assert response.status_code == 401
    assert "access_token" not in response.json()


async def test_same_key_in_parallel(alice, booking_payload):
    key = idem()
    results = await asyncio.gather(
        *(alice.post("/bookings", json=booking_payload, headers=key) for _ in range(2))
    )
    assert [r.status_code for r in results] == [201, 201]
    assert results[0].json() == results[1].json()


async def test_replay_after_cancel(alice, booking_payload):
    key = idem()
    first = await alice.post("/bookings", json=booking_payload, headers=key)
    assert first.status_code == 201
    path = f"/bookings/{first.json()['id']}"
    assert (await alice.post(path + "/cancel")).status_code == 200
    replay = await alice.post("/bookings", json=booking_payload, headers=key)
    assert replay.status_code == 201
    assert replay.json() == first.json()
    assert (await alice.get(path)).json()["status"] == "cancelled"


async def test_list_hides_foreign_bookings(alice, bob, booking_payload):
    created = await alice.post("/bookings", json=booking_payload, headers=idem())
    assert created.status_code == 201
    response = await bob.get(
        "/bookings", params={"resource_id": booking_payload["resource_id"]}
    )
    assert response.status_code == 200
    assert response.json()["data"] == []


async def test_check_in_only_for_owner(alice, bob, booking_payload):
    created = await alice.post("/bookings", json=booking_payload, headers=idem())
    path = f"/bookings/{created.json()['id']}"
    assert (await alice.post(path + "/confirm")).status_code == 200
    assert (await bob.post(path + "/check-in")).status_code == 403


async def test_cannot_choose_arrival_time(alice, booking_payload):
    created = await alice.post("/bookings", json=booking_payload, headers=idem())
    path = f"/bookings/{created.json()['id']}/check-in"
    response = await alice.post(
        path, json={"checked_in_at": booking_payload["starts_at"]}
    )
    assert response.status_code == 422


async def test_check_in_before_meeting(alice, booking_payload):
    created = await alice.post("/bookings", json=booking_payload, headers=idem())
    path = f"/bookings/{created.json()['id']}"
    assert (await alice.post(path + "/confirm")).status_code == 200
    response = await alice.post(path + "/check-in")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CHECK_IN_CLOSED"
