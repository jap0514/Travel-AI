from app.utils.sign_utils import generate_sign, verify_sign


def test_signature_round_trip() -> None:
    message = {
        "header": {
            "traceId": "trace-001",
            "timestamp": 1_700_000_000_000,
        },
        "body": {
            "taskId": 42,
            "status": "completed",
        },
    }
    secret = "test-secret"
    message["header"]["sign"] = generate_sign(
        message["header"]["traceId"],
        message["header"]["timestamp"],
        message["body"],
        secret,
    )

    assert verify_sign(message, secret)


def test_signature_rejects_tampered_body() -> None:
    message = {
        "header": {
            "traceId": "trace-002",
            "timestamp": 1_700_000_000_000,
        },
        "body": {
            "taskId": 42,
        },
    }
    secret = "test-secret"
    message["header"]["sign"] = generate_sign(
        message["header"]["traceId"],
        message["header"]["timestamp"],
        message["body"],
        secret,
    )
    message["body"]["taskId"] = 43

    assert not verify_sign(message, secret)
