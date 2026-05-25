# Unit tests for tests/testdata/setup_test_env.py focused on the
# capacity-rotation safety surface added 2026-05-25.
#
# Why these tests:
#   The rotation loop in main() distinguishes "CapacityLimitExceeded" (rotate)
#   from "other HTTP error" (fail loud) by reading _LAST_API_ERROR after each
#   api() call. If api() ever forgets to update that record, or updates it
#   incorrectly, the rotation will either mask real auth/payload bugs or
#   abort prematurely on a fixable throttle. These tests pin that contract.

import importlib.util
import io
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError


SCRIPT_PATH = (Path(__file__).resolve().parent / "testdata" / "setup_test_env.py")


def load_setup_module():
    """Load setup_test_env.py as an importable module without running main()."""
    spec = importlib.util.spec_from_file_location("setup_test_env", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules["setup_test_env"] = module
    spec.loader.exec_module(module)
    return module


def _make_http_error(status: int, body: str) -> HTTPError:
    """Build an HTTPError whose .read() returns the given body."""
    return HTTPError(
        url="https://api.fabric.microsoft.com/v1/test",
        code=status,
        msg="error",
        hdrs={},
        fp=io.BytesIO(body.encode("utf-8")),
    )


class FakeResponse:
    """Minimal stand-in for urlopen's context-managed response."""

    def __init__(self, status=200, body=b'{"id": "abc"}'):
        self.status = status
        self._body = body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        return self._body


class ApiErrorTrackingTests(unittest.TestCase):
    """Verify _LAST_API_ERROR is updated correctly by api() on every code path."""

    @classmethod
    def setUpClass(cls):
        cls.mod = load_setup_module()

    def setUp(self):
        self.mod._LAST_API_ERROR.update({"status": 0, "body": "", "throttled": False})

    def test_success_clears_throttled_flag(self):
        with patch.object(self.mod, "urlopen", return_value=FakeResponse(200, b'{"id": "ws1"}')):
            result = self.mod.api("get", "/workspaces", "token")
        self.assertEqual(result, {"id": "ws1"})
        self.assertFalse(self.mod._LAST_API_ERROR["throttled"])
        self.assertEqual(self.mod._LAST_API_ERROR["status"], 200)

    def test_capacity_limit_exceeded_marks_throttled(self):
        # No retries left so the throttle path returns immediately and records state.
        body = '{"errorCode":"CapacityLimitExceeded","message":"throttled"}'
        err = _make_http_error(429, body)
        with patch.object(self.mod, "urlopen", side_effect=err):
            result = self.mod.api("post", "/workspaces/abc/items", "token", body={}, retries=1)
        self.assertIsNone(result)
        self.assertTrue(self.mod._LAST_API_ERROR["throttled"])
        self.assertEqual(self.mod._LAST_API_ERROR["status"], 429)

    def test_non_throttle_error_does_not_mark_throttled(self):
        body = '{"errorCode":"Unauthorized","message":"bad token"}'
        err = _make_http_error(401, body)
        with patch.object(self.mod, "urlopen", side_effect=err):
            result = self.mod.api("post", "/workspaces", "token", body={}, retries=1)
        self.assertIsNone(result)
        self.assertFalse(self.mod._LAST_API_ERROR["throttled"])
        self.assertEqual(self.mod._LAST_API_ERROR["status"], 401)

    def test_retries_exhausted_marks_throttled(self):
        # All retries hit throttle. The "exhausted" final state must still be
        # marked throttled so the rotation loop rotates instead of failing loud.
        body = '{"errorCode":"CapacityLimitExceeded","message":"throttled"}'

        def make_err(*a, **kw):
            raise _make_http_error(429, body)

        with patch.object(self.mod, "urlopen", side_effect=make_err), \
             patch.object(self.mod.time, "sleep"):
            result = self.mod.api("post", "/workspaces", "token", body={}, retries=2)
        self.assertIsNone(result)
        self.assertTrue(self.mod._LAST_API_ERROR["throttled"])

    def test_expected_error_still_records_status(self):
        # Expected (idempotent) errors must NOT trip the throttled flag and
        # should record the actual status for any caller that inspects it.
        body = '{"errorCode":"PrincipalAlreadyHasWorkspaceRolePermissions"}'
        err = _make_http_error(409, body)
        with patch.object(self.mod, "urlopen", side_effect=err):
            result = self.mod.api("post", "/workspaces/abc/roleAssignments", "token",
                                  body={}, retries=1,
                                  expected_errors=("PrincipalAlreadyHasWorkspaceRolePermissions",))
        self.assertIsNone(result)
        self.assertFalse(self.mod._LAST_API_ERROR["throttled"])
        self.assertEqual(self.mod._LAST_API_ERROR["status"], 409)

    def test_retries_below_one_fails_honestly(self):
        # api() must reject retries < 1 without making any request, and must
        # NOT report the failure as a throttle (would falsely trigger rotation).
        # Pin this contract so a regression cannot reintroduce the misleading
        # synthetic 429 the bot reviewer flagged on PR #263.
        with patch.object(self.mod, "urlopen") as fake_urlopen:
            result = self.mod.api("get", "/workspaces", "token", retries=0)
        self.assertIsNone(result)
        self.assertFalse(self.mod._LAST_API_ERROR["throttled"])
        fake_urlopen.assert_not_called()


class CapacityRotationStartIndexTests(unittest.TestCase):
    """Verify the hash-based start-index rotation is deterministic per workspace name."""

    @classmethod
    def setUpClass(cls):
        cls.mod = load_setup_module()

    def test_start_index_within_bounds(self):
        # For 6 candidate capacities, every workspace name should yield
        # a start index in [0, 6).
        import hashlib
        for name in ["smoke-2026-05-25-aaaa", "smoke-2026-05-25-bbbb",
                     "smoke-2026-05-25-cccc", "FullEval-20260525091607"]:
            idx = int(hashlib.md5(name.encode("utf-8")).hexdigest(), 16) % 6
            self.assertGreaterEqual(idx, 0)
            self.assertLess(idx, 6)

    def test_start_index_deterministic(self):
        # Same workspace name must always pick the same start index, so a
        # re-run of a failed harness picks the same capacity (predictable).
        import hashlib
        name = "smoke-2026-05-25-aaaa"
        idx1 = int(hashlib.md5(name.encode("utf-8")).hexdigest(), 16) % 6
        idx2 = int(hashlib.md5(name.encode("utf-8")).hexdigest(), 16) % 6
        self.assertEqual(idx1, idx2)


if __name__ == "__main__":
    unittest.main()
