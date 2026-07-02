import io


def test_index_page_loads(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert b"PeerShare" in resp.data


def test_health_endpoint(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.get_json()["status"] == "ok"


def test_upload_page_loads(client):
    resp = client.get("/upload")
    assert resp.status_code == 200


def test_download_page_loads(client):
    resp = client.get("/download")
    assert resp.status_code == 200


def test_get_chain_returns_genesis_block(client):
    resp = client.get("/get_chain")
    assert resp.status_code == 200
    payload = resp.get_json()
    assert payload["length"] == 1
    assert payload["chain"][0]["sender"] == "N/A"


def test_full_upload_and_download_round_trip(client):
    data = {
        "sender_name": "Alice",
        "receiver_name": "Bob",
        "file_key": "correct-horse-battery-staple",
        "file": (io.BytesIO(b"integration test payload"), "note.txt"),
    }
    resp = client.post("/add_file", data=data, content_type="multipart/form-data")
    assert resp.status_code == 200
    assert b"Share this hash" in resp.data

    chain = client.get("/get_chain").get_json()
    assert chain["length"] == 2
    file_hash = chain["chain"][-1]["file_hash"]
    assert chain["chain"][-1]["original_filename"] == "note.txt"

    resp2 = client.post(
        "/retrieve_file",
        data={"file_hash": file_hash, "file_key": "correct-horse-battery-staple"},
    )
    assert resp2.status_code == 200
    assert resp2.data == b"integration test payload"


def test_download_with_wrong_key_fails(client):
    data = {
        "sender_name": "Alice",
        "receiver_name": "Bob",
        "file_key": "the-real-key",
        "file": (io.BytesIO(b"secret payload"), "secret.txt"),
    }
    client.post("/add_file", data=data, content_type="multipart/form-data")
    chain = client.get("/get_chain").get_json()
    file_hash = chain["chain"][-1]["file_hash"]

    resp = client.post(
        "/retrieve_file",
        data={"file_hash": file_hash, "file_key": "totally-wrong-key"},
    )
    assert resp.status_code == 400


def test_upload_rejects_disallowed_extension(client):
    data = {
        "sender_name": "Alice",
        "receiver_name": "Bob",
        "file_key": "some-key-value",
        "file": (io.BytesIO(b"MZ\x90\x00fake exe"), "payload.exe"),
    }
    resp = client.post("/add_file", data=data, content_type="multipart/form-data")
    assert resp.status_code == 400
    assert b"Unsupported file type" in resp.data


def test_upload_rejects_spoofed_extension(client):
    data = {
        "sender_name": "Alice",
        "receiver_name": "Bob",
        "file_key": "some-key-value",
        # .png extension but no PNG magic bytes
        "file": (io.BytesIO(b"not really a png file"), "fake.png"),
    }
    resp = client.post("/add_file", data=data, content_type="multipart/form-data")
    assert resp.status_code == 400
    assert b"does not match" in resp.data


def test_download_missing_hash_returns_error(client):
    resp = client.post("/retrieve_file", data={"file_hash": "", "file_key": "abc"})
    assert resp.status_code == 400
