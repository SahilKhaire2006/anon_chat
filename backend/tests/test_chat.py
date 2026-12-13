from fastapi.testclient import TestClient

from app.main import app, manager


def test_health_endpoint() -> None:
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert isinstance(data["online"], int)


def test_root_endpoint() -> None:
    client = TestClient(app)
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["service"] == "anon-group-chat"


def test_anonymous_group_chat_broadcast() -> None:
    manager.history.clear()
    client = TestClient(app)

    with client.websocket_connect("/ws") as ws1:
        welcome1 = ws1.receive_json()
        assert welcome1["type"] == "welcome"
        assert welcome1["user"].startswith("Anon-")
        assert welcome1["online"] == 1

        join1 = ws1.receive_json()
        assert join1["type"] == "system"
        assert welcome1["user"] in join1["text"]

        with client.websocket_connect("/ws") as ws2:
            welcome2 = ws2.receive_json()
            assert welcome2["type"] == "welcome"
            assert welcome2["user"].startswith("Anon-")
            assert welcome2["user"] != welcome1["user"]
            assert welcome2["online"] == 2

            join2_on_ws1 = ws1.receive_json()
            join2_on_ws2 = ws2.receive_json()
            assert join2_on_ws1["type"] == "system"
            assert join2_on_ws2["type"] == "system"
            assert join2_on_ws1["online"] == 2

            ws1.send_json({"text": "Hello everyone"})
            msg_on_ws1 = ws1.receive_json()
            msg_on_ws2 = ws2.receive_json()

            assert msg_on_ws1["type"] == "message"
            assert msg_on_ws1["user"] == welcome1["user"]
            assert msg_on_ws1["text"] == "Hello everyone"
            assert msg_on_ws2 == msg_on_ws1

            # Empty messages should be ignored
            ws1.send_json({"text": "   "})

        # After ws2 disconnects, ws1 should receive a leave notice
        leave_msg = ws1.receive_json()
        assert leave_msg["type"] == "system"
        assert welcome2["user"] in leave_msg["text"]
        assert leave_msg["online"] == 1
