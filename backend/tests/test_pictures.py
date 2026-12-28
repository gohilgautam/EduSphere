from sqlalchemy import select

from app import models as m

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 40


def send(client, path, data=PNG):
    return client.post(path, files={"file": ("x.png", data, "image/png")})


def test_everyone_can_change_their_own_picture(as_user):
    for role in m.ROLES:
        c = as_user("superadmin" if role == "super_admin" else role)
        r = send(c, "/api/auth/photo")
        assert r.status_code == 200, r.text
        assert c.get("/api/meta").json()["user"]["photo"] == r.json()["url"]
        got = c.get(r.json()["url"])
        assert (got.content, got.headers["content-type"]) == (PNG, "image/png")
    t, admin = as_user("teacher"), as_user("school_admin")
    old, new = t.get("/api/meta").json()["user"]["photo"], send(t, "/api/auth/photo").json()["url"]
    assert old != new and t.get(old).status_code == 404
    assert admin.get(new).status_code == 200
    assert as_user("superadmin").get(new).status_code == 200
    for key in ("users", "staff"):
        assert new in [r.get("_photo") for r in admin.get(f"/api/r/{key}?size=200").json()["items"]]
    assert t.delete("/api/auth/photo").status_code == 204
    assert t.get("/api/meta").json()["user"]["photo"] is None and t.get(new).status_code == 404


def test_pictures_are_private_and_checked(as_user, anon, db):
    c = as_user("principal")
    url = send(c, "/api/auth/photo").json()["url"]
    assert anon.get(url).status_code == 401 and send(anon, "/api/auth/photo").status_code == 401
    other = db.scalar(select(m.User).join(m.School, m.School.id == m.User.school_id).where(m.School.code == "OTHER"))
    assert as_user(other.username).get(url).status_code == 404
    assert send(c, "/api/auth/photo", b"<svg onload='x'/>").status_code == 422
    assert send(c, "/api/auth/photo", PNG + b"0" * 1_000_000).status_code == 413


def test_school_logo(as_user):
    boss = as_user("superadmin")
    assert send(as_user("teacher"), "/api/pictures").status_code == 403
    r = send(boss, "/api/pictures")
    assert r.status_code == 201
    school = boss.get("/api/r/schools").json()["items"][0]
    saved = boss.patch(f"/api/r/schools/{school['id']}", json={"logo_url": r.json()["url"]})
    assert saved.json()["logo_url"] == r.json()["url"]
    assert as_user("student").get(r.json()["url"]).content == PNG
