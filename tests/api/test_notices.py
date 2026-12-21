"""
NSS ERP - Notice board API (owner request 2026-12-21): posting, editing, pinning, archiving, files and the posting reach.
Needs the bootstrapped local database (a rebuild so ddl/17_notices and the NOTICE_MANAGE patch ran); every test is rolled back by
tests/conftest.py. Reading by an audience of members is covered by the audience SQL assertions in test_notice_service.py and the
reach rules below; a second-member scenario needs seeded members and is left to the browser pass.
"""
import base64

import pytest

pytestmark = pytest.mark.integration

B = "/api/v1/notices"
PDF = b"%PDF-1.4 notice"


def _b64(raw: bytes) -> str:
    return base64.b64encode(raw).decode()


@pytest.fixture()
def kendra(authed_client):
    r = authed_client.get(f"{B}/manage/reference")
    assert r.status_code == 200, r.text
    orgs = r.json()["posting_organizations"]
    assert orgs, "the NSS ERP administrator should be able to post for the Kendra"
    return orgs[0]["organization_pk"]


def _payload(org, **kw):
    body = {"organization_pk": org, "title": "Test notice", "body": "Hello members",
            "targets": [{"organization_pk": org, "include_sub_organizations": True}], "links": [], "is_pinned": False}
    body.update(kw)
    return body


class TestPosting:
    def test_reference_lists_the_limits(self, authed_client, kendra):
        r = authed_client.get(f"{B}/manage/reference").json()
        assert r["limits"]["max_files"] == 5 and r["limits"]["max_links"] == 5 and r["limits"]["max_file_bytes"] == 2097152

    def test_post_a_notice(self, authed_client, kendra):
        r = authed_client.post(B, json=_payload(kendra, is_pinned=True, links=[{"label": "Form", "url": "https://example.org/f"}]))
        assert r.status_code == 201, r.text
        n = r.json()
        assert n["notice_id"].startswith("NTC") and n["is_pinned"] is True and n["notice_status"] == "PUBLISHED"
        assert len(n["targets"]) == 1 and n["targets"][0]["include_sub_organizations"] is True
        assert n["links"][0]["link_url"] == "https://example.org/f"

    def test_a_notice_needs_a_target(self, authed_client, kendra):
        assert authed_client.post(B, json=_payload(kendra, targets=[])).status_code == 422

    def test_a_link_must_be_https(self, authed_client, kendra):
        r = authed_client.post(B, json=_payload(kendra, links=[{"label": "x", "url": "http://example.org"}]))
        assert r.status_code == 422 and "https" in r.text

    def test_the_same_organization_twice_is_refused(self, authed_client, kendra):
        t = {"organization_pk": kendra, "include_sub_organizations": True}
        assert authed_client.post(B, json=_payload(kendra, targets=[t, t])).status_code == 422

    def test_more_than_five_links_are_refused(self, authed_client, kendra):
        links = [{"label": f"l{i}", "url": "https://example.org"} for i in range(6)]
        assert authed_client.post(B, json=_payload(kendra, links=links)).status_code == 422


class TestChanging:
    def _post(self, client, kendra, **kw):
        r = client.post(B, json=_payload(kendra, **kw))
        assert r.status_code == 201, r.text
        return r.json()

    def test_edit_replaces_the_lists_that_are_sent(self, authed_client, kendra):
        n = self._post(authed_client, kendra, links=[{"label": "a", "url": "https://example.org/a"}])
        r = authed_client.patch(f"{B}/{n['notice_pk']}", json={"title": "Changed", "links": [{"label": "b", "url": "https://example.org/b"}]})
        assert r.status_code == 200, r.text
        out = r.json()
        assert out["title"] == "Changed" and [l["link_label"] for l in out["links"]] == ["b"] and out["body"] == "Hello members"

    def test_pin_and_unpin(self, authed_client, kendra):
        n = self._post(authed_client, kendra)
        assert authed_client.post(f"{B}/{n['notice_pk']}/pin").json()["is_pinned"] is True
        assert authed_client.post(f"{B}/{n['notice_pk']}/unpin").json()["is_pinned"] is False

    def test_archive_is_final(self, authed_client, kendra):
        n = self._post(authed_client, kendra, is_pinned=True)
        r = authed_client.post(f"{B}/{n['notice_pk']}/archive", json={"reason": "old"})
        assert r.status_code == 200 and r.json()["notice_status"] == "ARCHIVED" and r.json()["is_pinned"] is False
        assert authed_client.patch(f"{B}/{n['notice_pk']}", json={"title": "x"}).status_code == 422
        assert authed_client.post(f"{B}/{n['notice_pk']}/pin").status_code == 422
        assert authed_client.post(f"{B}/{n['notice_pk']}/archive", json={}).status_code == 422

    def test_the_manage_list_shows_every_status_with_its_audience(self, authed_client, kendra):
        n = self._post(authed_client, kendra)
        authed_client.post(f"{B}/{n['notice_pk']}/archive", json={})
        items = authed_client.get(f"{B}/manage", params={"status": "ARCHIVED", "q": n["notice_id"]}).json()["items"]
        assert [i["notice_id"] for i in items] == [n["notice_id"]] and items[0]["targets"]


class TestFiles:
    def _notice(self, client, kendra):
        return client.post(B, json=_payload(kendra)).json()["notice_pk"]

    def test_attach_download_and_remove(self, authed_client, kendra):
        pk = self._notice(authed_client, kendra)
        r = authed_client.post(f"{B}/{pk}/attachments", json={"file_name": "a.pdf", "content_type": "application/pdf", "data_base64": _b64(PDF)})
        assert r.status_code == 201, r.text
        apk = r.json()["notice_attachment_pk"]
        d = authed_client.get(f"{B}/{pk}/attachments/{apk}")
        assert d.status_code == 200 and d.content == PDF and d.headers["x-content-type-options"] == "nosniff"
        assert 'attachment; filename="a.pdf"' in d.headers["content-disposition"]
        assert authed_client.delete(f"{B}/{pk}/attachments/{apk}").status_code == 204
        assert authed_client.get(f"{B}/{pk}/attachments/{apk}").status_code == 404

    def test_the_list_never_carries_the_bytes(self, authed_client, kendra):
        pk = self._notice(authed_client, kendra)
        authed_client.post(f"{B}/{pk}/attachments", json={"file_name": "a.pdf", "content_type": "application/pdf", "data_base64": _b64(PDF)})
        att = authed_client.get(f"{B}/{pk}").json()["attachments"][0]
        assert set(att) == {"notice_attachment_pk", "file_name", "content_type", "file_size_bytes"} and att["file_size_bytes"] == len(PDF)

    @pytest.mark.parametrize("name,ctype,raw", [
        ("a.exe", "application/x-msdownload", b"MZ"), ("fake.pdf", "application/pdf", b"MZ not a pdf"), ("empty.pdf", "application/pdf", b""),
    ])
    def test_bad_files_are_refused(self, authed_client, kendra, name, ctype, raw):
        pk = self._notice(authed_client, kendra)
        r = authed_client.post(f"{B}/{pk}/attachments", json={"file_name": name, "content_type": ctype, "data_base64": _b64(raw) or "AA=="})
        assert r.status_code == 422

    def test_a_sixth_file_is_refused(self, authed_client, kendra):
        pk = self._notice(authed_client, kendra)
        body = {"file_name": "a.pdf", "content_type": "application/pdf", "data_base64": _b64(PDF)}
        for _ in range(5):
            assert authed_client.post(f"{B}/{pk}/attachments", json=body).status_code == 201
        assert authed_client.post(f"{B}/{pk}/attachments", json=body).status_code == 422


class TestReading:
    def test_my_list_and_unseen_count_answer(self, authed_client):
        r = authed_client.get(B)
        assert r.status_code == 200 and {"items", "total", "unseen_count"} <= set(r.json())
        assert authed_client.get(f"{B}/unseen-count").json()["unseen_count"] >= 0

    def test_marking_everything_seen_leaves_nothing_unseen(self, authed_client):
        assert authed_client.post(f"{B}/seen").status_code == 200
        assert authed_client.get(f"{B}/unseen-count").json()["unseen_count"] == 0

    def test_an_unknown_notice_is_a_404(self, authed_client):
        assert authed_client.get(f"{B}/00000000-0000-0000-0000-000000000001").status_code == 404
