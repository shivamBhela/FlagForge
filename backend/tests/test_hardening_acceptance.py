import io
import stat
import uuid
import zipfile
from email.message import Message
from urllib.error import HTTPError
from unittest.mock import patch

import pytest

from app.models.code_intelligence import ScanStatus
from app.models.organization import OrgRole
from app.services import scanner as scanner_module
from app.services.scanner import CodeScanner, strip_comments_preserving_lines


def _zip_source(path="repo-root/src/flags.ts", source='flagsmith.hasFeature("checkout_v2");'):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(path, source)
    return buffer.getvalue()


def test_python_scanner_tracks_sdk_imports_and_rejects_unrelated_methods():
    scanner = CodeScanner(db=None, organization_id=uuid.uuid4())
    source = '''
import logging
from flagsmith import Flagsmith as Client
from flagsmith import has_feature as enabled
logger = logging.getLogger(__name__)
client = Client(environment_key="test")

class Checkout:
    def decide(self, flag_name):
        logger.is_enabled("debug")
        if client.get_feature_value("checkout_v2"):
            return enabled("payments_v2")
        return client.has_feature(flag_name)
'''
    results = scanner.scan_python_content(source, "services/checkout.py")
    assert [(item["flag_key"], item["symbol_name"]) for item in results] == [
        ("checkout_v2", "decide"),
        ("payments_v2", "decide"),
        ("[dynamic_reference]", "decide"),
    ]
    assert results[-1]["parser_confidence"] < 1.0
    assert results[0]["line_number"] == 11


def test_javascript_scanner_handles_multiline_aliases_comments_and_dynamic_values():
    scanner = CodeScanner(db=None, organization_id=uuid.uuid4())
    source = '''
import { useFlags as useFeatureFlags } from "flagsmith/react";
const text = "https://example.test// flagsmith.hasFeature('string_only')";
// flagsmith.hasFeature("comment_line")
/*
flagsmith.hasFeature("comment_block")
*/
function Checkout() {
  const flags = useFeatureFlags([
    "checkout_v2",
    `payments_v2`,
  ]);
  flagsmith.hasFeature(
    "new_checkout",
  );
  flagsmith.hasFeature(flagName);
  return flags;
}
'''
    results = scanner.scan_regex_content(source, "src/checkout.tsx")
    assert [(item["flag_key"], item["line_number"]) for item in results] == [
        ("checkout_v2", 10),
        ("payments_v2", 11),
        ("new_checkout", 14),
        ("[dynamic_reference]", 16),
    ]
    assert all("comment_" not in item["flag_key"] for item in results)
    assert all(item["symbol_name"] == "Checkout" for item in results)


def test_javascript_scanner_ignores_unrelated_methods_and_handles_incomplete_source():
    scanner = CodeScanner(db=None, organization_id=uuid.uuid4())
    assert scanner.scan_regex_content('logger.isEnabled("debug")', "src/log.ts") == []
    result = scanner.scan_regex_content('flagsmith.hasFeature("partial_flag"', "src/partial.js")
    assert len(result) == 1
    assert result[0]["flag_key"] == "partial_flag"


def test_comment_stripping_preserves_comment_markers_inside_strings_and_templates():
    source = 'const url = "https://host/path//part";\nconst text = `/* keep */`; // remove\n'
    cleaned = strip_comments_preserving_lines(source)
    assert 'https://host/path//part' in cleaned
    assert '/* keep */' in cleaned
    assert 'remove' not in cleaned
    assert cleaned.count("\n") == source.count("\n")


def test_archive_rejects_invalid_urls_before_network_access():
    invalid_urls = [
        "http://github.com/owner/repo",
        "https://github.com.evil.test/owner/repo",
        "https://user@github.com/owner/repo",
        "https://github.com/owner/repo/tree/main",
        "https://github.com/owner/repo?download=1",
        "https://github.com/owner%2Frepo/project",
        "https://github.com:444/owner/repo",
    ]
    with patch.object(scanner_module.urllib.request, "build_opener") as build_opener:
        for url in invalid_urls:
            with pytest.raises(ValueError):
                CodeScanner.fetch_public_github_zip(url)
        build_opener.assert_not_called()


def test_archive_redirect_is_validated_before_following():
    class EvilRedirectOpener:
        def open(self, request, timeout):
            headers = Message()
            headers["Location"] = "https://attacker.invalid/archive.zip"
            raise HTTPError(request.full_url, 302, "Found", headers, io.BytesIO(b""))

    with patch.object(scanner_module.urllib.request, "build_opener", return_value=EvilRedirectOpener()):
        with pytest.raises(ValueError, match="unapproved destination"):
            CodeScanner.fetch_public_github_zip("https://github.com/owner/repo", ref="feature/branch")


def test_archive_ref_is_encoded_and_token_is_not_forwarded_to_codeload(monkeypatch):
    requests = []

    class Response(io.BytesIO):
        def __init__(self, body):
            super().__init__(body)
            self.headers = Message()
            self.headers["Content-Length"] = str(len(body))

    class RedirectThenArchiveOpener:
        def open(self, request, timeout):
            requests.append(request)
            if len(requests) == 1:
                headers = Message()
                headers["Location"] = "https://codeload.github.com/owner/repo/zip/abc123"
                raise HTTPError(request.full_url, 302, "Found", headers, io.BytesIO(b""))
            return Response(b"archive")

    # A process-wide token must never be shared across organization scans.
    monkeypatch.setenv("GITHUB_TOKEN", "global-shared-token-must-be-ignored")
    with patch.object(scanner_module.urllib.request, "build_opener", return_value=RedirectThenArchiveOpener()):
        assert CodeScanner.fetch_public_github_zip("https://github.com/owner/repo", ref="feature/branch") == b"archive"

    assert "feature%2Fbranch" in requests[0].full_url
    assert requests[0].get_header("Authorization") is None
    assert requests[1].get_header("Authorization") is None

    requests.clear()
    with patch.object(scanner_module.urllib.request, "build_opener", return_value=RedirectThenArchiveOpener()):
        assert CodeScanner.fetch_public_github_zip(
            "https://github.com/owner/repo",
            ref="feature/branch",
            github_token="organization-scoped-token",
        ) == b"archive"
    assert requests[0].get_header("Authorization") == "Bearer organization-scoped-token"
    assert requests[1].get_header("Authorization") is None


def test_archive_extraction_skips_symlinks_binary_files_and_traversal():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("repo-root/../escape.py", "flagsmith.has_feature('escape')")
        archive.writestr("repo-root/src/image.py", b"\x00\xffbinary")
        symlink = zipfile.ZipInfo("repo-root/src/link.py")
        symlink.create_system = 3
        symlink.external_attr = (stat.S_IFLNK | 0o777) << 16
        archive.writestr(symlink, "../outside.py")
        archive.writestr("repo-root/src/valid.py", "flagsmith.has_feature('valid')")

    files = CodeScanner.extract_source_files_from_zip(buffer.getvalue())
    assert files == {"src/valid.py": "flagsmith.has_feature('valid')"}


def test_archive_extraction_enforces_decompressed_size_and_file_limits(monkeypatch):
    monkeypatch.setattr(scanner_module, "MAX_REPOSITORY_BYTES", 16)
    with pytest.raises(ValueError, match="Expanded archive"):
        CodeScanner.extract_source_files_from_zip(_zip_source(source="x" * 100))

    monkeypatch.setattr(scanner_module, "MAX_REPOSITORY_BYTES", 50 * 1024 * 1024)
    monkeypatch.setattr(scanner_module, "MAX_FILE_BYTES", 8)
    with pytest.raises(ValueError, match="file limit"):
        CodeScanner.extract_source_files_from_zip(_zip_source(source="x" * 100))


def _create_user_and_login(client, email):
    registered = client.post("/api/v1/auth/register", json={
        "email": email, "password": "Password123!", "full_name": email.split("@")[0]
    })
    assert registered.status_code == 201, registered.text
    response = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123!"})
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def test_role_matrix_project_repository_scan_and_owner_transitions(client, monkeypatch):
    owner_headers = _create_user_and_login(client, "owner@roles.example")
    organization = client.post("/api/v1/organizations", json={"name": "Role Matrix"}, headers=owner_headers).json()
    org_id = organization["id"]

    role_headers = {OrgRole.OWNER: owner_headers}
    for role in (OrgRole.ADMIN, OrgRole.DEVELOPER, OrgRole.VIEWER):
        email = f"{role.value.lower()}@roles.example"
        headers = _create_user_and_login(client, email)
        added = client.post(f"/api/v1/organizations/{org_id}/members", json={
            "email": email, "role": role.value
        }, headers=owner_headers)
        assert added.status_code == 201, added.text
        role_headers[role] = headers

    # Admins manage ordinary members, not other administrators or ownership.
    for role in (OrgRole.OWNER, OrgRole.ADMIN):
        email = f"blocked-{role.value.lower()}@roles.example"
        _create_user_and_login(client, email)
        denied = client.post(f"/api/v1/organizations/{org_id}/members", json={
            "email": email, "role": role.value
        }, headers=role_headers[OrgRole.ADMIN])
        assert denied.status_code == 403

    project_by_role = {}
    for role, headers in role_headers.items():
        response = client.post(f"/api/v1/organizations/{org_id}/projects", json={
            "name": f"{role.value} project", "create_default_environments": True
        }, headers=headers)
        if role in (OrgRole.OWNER, OrgRole.ADMIN):
            assert response.status_code == 201, response.text
            project_by_role[role] = response.json()["id"]
        else:
            assert response.status_code == 403

    project_id = project_by_role[OrgRole.OWNER]
    foreign_owner = _create_user_and_login(client, "foreign-owner@roles.example")
    foreign_org = client.post("/api/v1/organizations", json={"name": "Foreign Org"}, headers=foreign_owner).json()["id"]
    foreign_project = client.post(f"/api/v1/organizations/{foreign_org}/projects", json={
        "name": "Foreign Project"
    }, headers=foreign_owner).json()["id"]
    mismatch = client.post(f"/api/v1/organizations/{org_id}/repositories", json={
        "name": "mismatch", "repo_url": "https://github.com/owner/repo", "project_id": foreign_project
    }, headers=owner_headers)
    assert mismatch.status_code == 404

    repo_by_role = {}
    for role, headers in role_headers.items():
        response = client.post(f"/api/v1/organizations/{org_id}/repositories", json={
            "name": f"{role.value}-repo", "repo_url": "https://github.com/owner/repo", "project_id": project_id
        }, headers=headers)
        if role in (OrgRole.OWNER, OrgRole.ADMIN):
            assert response.status_code == 201, response.text
            repo_by_role[role] = response.json()["id"]
        else:
            assert response.status_code == 403

    monkeypatch.setattr(CodeScanner, "fetch_public_github_zip", staticmethod(lambda url, ref=None: _zip_source()))
    hardcoded_sample = client.post(
        f"/api/v1/organizations/{org_id}/repositories/{repo_by_role[OrgRole.OWNER]}/scan",
        json={"custom_files": {"src/fake.ts": 'flagsmith.hasFeature("fake")'}},
        headers=owner_headers,
    )
    assert hardcoded_sample.status_code == 422
    background_sample = client.post(
        f"/api/v1/organizations/{org_id}/jobs/repository-scan",
        json={"repository_id": repo_by_role[OrgRole.OWNER], "custom_files": {"fake.ts": "sample"}},
        headers=owner_headers,
    )
    assert background_sample.status_code == 422
    for role, headers in role_headers.items():
        response = client.post(
            f"/api/v1/organizations/{org_id}/repositories/{repo_by_role[OrgRole.OWNER]}/scan",
            json={"branch": "main"},
            headers=headers,
        )
        if role in (OrgRole.OWNER, OrgRole.ADMIN, OrgRole.DEVELOPER):
            assert response.status_code == 200, response.text
            assert response.json()["status"] == ScanStatus.COMPLETED.value
            assert response.json()["findings_count"] == 1
        else:
            assert response.status_code == 403

    members = client.get(f"/api/v1/organizations/{org_id}/members", headers=owner_headers).json()
    owner_member = next(member for member in members if member["role"] == "OWNER")
    second_email = "second-owner@roles.example"
    _create_user_and_login(client, second_email)
    second = client.post(f"/api/v1/organizations/{org_id}/members", json={
        "email": second_email, "role": "OWNER"
    }, headers=owner_headers)
    assert second.status_code == 201
    demoted = client.patch(f"/api/v1/organizations/{org_id}/members/{owner_member['id']}", json={
        "role": "DEVELOPER"
    }, headers=owner_headers)
    assert demoted.status_code == 200
    last_owner = client.patch(f"/api/v1/organizations/{org_id}/members/{second.json()['id']}", json={
        "role": "ADMIN"
    }, headers=role_headers[OrgRole.ADMIN])
    assert last_owner.status_code == 403  # Admin cannot manage an owner.
    final_owner_headers = {"Authorization": "Bearer " + client.post("/api/v1/auth/login", json={
        "email": second_email, "password": "Password123!"
    }).json()["access_token"]}
    last_owner_demote = client.patch(f"/api/v1/organizations/{org_id}/members/{second.json()['id']}", json={
        "role": "DEVELOPER"
    }, headers=final_owner_headers)
    assert last_owner_demote.status_code == 409
    last_owner_remove = client.delete(
        f"/api/v1/organizations/{org_id}/members/{second.json()['id']}", headers=final_owner_headers
    )
    assert last_owner_remove.status_code == 409


def test_repository_registration_rejects_non_github_urls(client):
    owner_headers = _create_user_and_login(client, "url-owner@urls.example")
    org_id = client.post("/api/v1/organizations", json={"name": "URL Org"}, headers=owner_headers).json()["id"]
    response = client.post(f"/api/v1/organizations/{org_id}/repositories", json={
        "name": "bad", "repo_url": "https://attacker.invalid/repo"
    }, headers=owner_headers)
    assert response.status_code == 422


def test_empty_repository_scan_is_persisted_as_failed(client, monkeypatch):
    owner_headers = _create_user_and_login(client, "empty-scan@urls.example")
    org_id = client.post("/api/v1/organizations", json={"name": "Empty Scan"}, headers=owner_headers).json()["id"]
    repository = client.post(f"/api/v1/organizations/{org_id}/repositories", json={
        "name": "empty", "repo_url": "https://github.com/owner/repo"
    }, headers=owner_headers).json()
    monkeypatch.setattr(CodeScanner, "fetch_public_github_zip", staticmethod(lambda url, ref=None: _zip_source("repo-root/README.md", "no source")))
    result = client.post(f"/api/v1/organizations/{org_id}/repositories/{repository['id']}/scan", json={}, headers=owner_headers)
    assert result.status_code == 200
    assert result.json()["status"] == ScanStatus.FAILED.value
    assert "No scannable source code" in result.json()["error_message"]


def test_incident_explanation_reports_missing_evidence_without_fake_metrics(client):
    headers = _create_user_and_login(client, "evidence@risk.example")
    org_id = client.post("/api/v1/organizations", json={"name": "Evidence Org"}, headers=headers).json()["id"]
    result = client.get(
        f"/api/v1/organizations/{org_id}/incidents/explain?flag_key=unknown_flag&environment_name=staging",
        headers=headers,
    )
    assert result.status_code == 200
    body = result.json()
    assert body["risk_score"] is None
    assert body["affected_services"] == []
    assert "Insufficient evidence" in body["summary"]
    assert any("No matching telemetry" in item for item in body["missing_evidence"])
    assert not any("5.2" in str(item) or "420" in str(item) for item in body["evidence"])

    risk = client.post(
        f"/api/v1/organizations/{org_id}/guardian/evaluate?flag_key=unknown_flag&environment_name=staging",
        headers=headers,
    )
    assert risk.status_code == 200
    risk_body = risk.json()
    assert risk_body["velocity_score"] is None
    assert risk_body["factors"]["rollout_velocity"]["value"] is None
    assert risk_body["factors"]["rollout_velocity"]["evidence_status"] == "INSUFFICIENT"
    assert risk_body["factors"]["dependency_impact"]["value"] is None
    assert risk_body["factors"]["dependency_impact"]["score_input"] == 100.0
    assert risk_body["recommended_action"] == "MANUAL_APPROVAL_REQUIRED"
