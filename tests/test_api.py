from pypdf import PdfReader


def upload(client, path):
    with open(path, "rb") as fh:
        r = client.post("/api/upload", files={"file": (path.name, fh, "application/pdf")})
    assert r.status_code == 200, r.text
    return r.json()["file"]["id"]


def test_upload(client, sample_pdf):
    fid = upload(client, sample_pdf)
    assert isinstance(fid, str) and len(fid) == 32


def test_upload_empty_file_rejected(client):
    r = client.post("/api/upload", files={"file": ("empty.pdf", b"", "application/pdf")})
    assert r.status_code == 400


def test_process_merge_roundtrip(client, sample_pdf, sample_pdf_2):
    ids = [upload(client, sample_pdf), upload(client, sample_pdf_2)]
    r = client.post("/api/process/merge", json={"file_ids": ids, "options": {}})
    assert r.status_code == 200, r.text
    out = r.json()["files"]
    assert len(out) == 1
    down = client.get(f"/api/download/{out[0]['file_id']}")
    assert down.status_code == 200
    assert len(down.content) == out[0]["size"]
    assert len(PdfReader(__import__("io").BytesIO(down.content)).pages) == 5


def test_process_unknown_tool(client, sample_pdf):
    fid = upload(client, sample_pdf)
    r = client.post("/api/process/does-not-exist", json={"file_ids": [fid], "options": {}})
    assert r.status_code == 404


def test_process_no_files(client):
    r = client.post("/api/process/merge", json={"file_ids": [], "options": {}})
    assert r.status_code == 422


def test_process_missing_file(client):
    r = client.post("/api/process/merge", json={"file_ids": ["nonexistent"], "options": {}})
    assert r.status_code == 404


def test_process_unlock_wrong_password(client, protected_pdf):
    fid = upload(client, protected_pdf)
    r = client.post(
        "/api/process/unlock",
        json={"file_ids": [fid], "options": {"password": "wrong"}},
    )
    assert r.status_code == 422
    assert "Incorrect password" in r.json()["detail"]


def test_download_missing(client):
    assert client.get("/api/download/nope").status_code == 404


def test_split_via_api(client, sample_pdf):
    fid = upload(client, sample_pdf)
    r = client.post("/api/process/split", json={"file_ids": [fid], "options": {"mode": "all"}})
    assert r.status_code == 200, r.text
    assert len(r.json()["files"]) == 3


def test_process_rotate_non_numeric_angle(client, sample_pdf):
    fid = upload(client, sample_pdf)
    r = client.post(
        "/api/process/rotate",
        json={"file_ids": [fid], "options": {"angle": "abc"}},
    )
    assert r.status_code == 422
    assert "Rotation angle" in r.json()["detail"]


def test_homepage_served(client):
    r = client.get("/")
    assert r.status_code == 200
