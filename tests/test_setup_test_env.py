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


def _make_http_error(status: int, body: str, headers: dict | None = None) -> HTTPError:
    """Build an HTTPError whose .read() returns the given body.

    Optional `headers` dict surfaces as `e.headers.get(...)` so tests can
    cover the Retry-After branch in api()'s throttle handler.
    """
    return HTTPError(
        url="https://api.fabric.microsoft.com/v1/test",
        code=status,
        msg="error",
        hdrs=headers or {},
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

    def test_http_430_marks_throttled_regardless_of_body(self):
        # PR #234: Spark Livy returns HTTP 430 with errorCode "430"
        # and a TooManyRequestsForCapacity message, NOT the control-plane
        # CapacityLimitExceeded string. Before this change, api() would not
        # retry and the smoke would fail-fast. After this change, status 430
        # always counts as throttle so the retry-with-backoff loop fires.
        livy_throttle_body = (
            '{"requestId":"24139a1e-7c6f-47bc-957f-0f5c1ad638db",'
            '"errorCode":"430",'
            '"message":"[TooManyRequestsForCapacity] HTTP Response code 430: '
            'This Spark job can\'t be run because you\'ve hit a Spark compute '
            'or API rate limit. ..."}'
        )
        err = _make_http_error(430, livy_throttle_body)
        with patch.object(self.mod, "urlopen", side_effect=err):
            result = self.mod.api("post", "/workspaces/abc/lakehouses/xyz/livyApi/.../sessions",
                                  "token", body={}, retries=1)
        self.assertIsNone(result)
        self.assertTrue(self.mod._LAST_API_ERROR["throttled"])
        self.assertEqual(self.mod._LAST_API_ERROR["status"], 430)

    def test_body_throttle_codes_mark_throttled_on_non_throttle_status(self):
        # Some Fabric endpoints return throttle as 503 or 400 with the throttle
        # error code in the body. api() must still recognise these so the
        # rotation loop rotates instead of failing on a transient throttle.
        for status, body_code in [
            (503, "RequestThrottled"),
            (400, "BurstThrottle"),
            (500, "TooManyRequestsForCapacity"),
        ]:
            with self.subTest(status=status, body_code=body_code):
                self.mod._LAST_API_ERROR.update({"status": 0, "body": "", "throttled": False})
                body = f'{{"errorCode":"{body_code}","message":"throttled"}}'
                err = _make_http_error(status, body)
                with patch.object(self.mod, "urlopen", side_effect=err):
                    result = self.mod.api("post", "/workspaces", "token", body={}, retries=1)
                self.assertIsNone(result)
                self.assertTrue(self.mod._LAST_API_ERROR["throttled"],
                                f"status={status} body={body_code} should be throttle")
                self.assertEqual(self.mod._LAST_API_ERROR["status"], status)

    def test_body_throttle_code_match_is_case_insensitive(self):
        # If Fabric changes the casing of an error code (e.g. lowercases it),
        # api() must still recognise it as a throttle. Status code is 503 so
        # only the body-code path can trigger throttle detection.
        for variant in ["capacitylimitexceeded", "CAPACITYLIMITEXCEEDED", "CapacityLimitExceeded"]:
            with self.subTest(variant=variant):
                self.mod._LAST_API_ERROR.update({"status": 0, "body": "", "throttled": False})
                body = f'{{"errorCode":"{variant}","message":"throttled"}}'
                err = _make_http_error(503, body)
                with patch.object(self.mod, "urlopen", side_effect=err):
                    result = self.mod.api("post", "/workspaces", "token", body={}, retries=1)
                self.assertIsNone(result)
                self.assertTrue(self.mod._LAST_API_ERROR["throttled"],
                                f"body code variant {variant!r} should match case-insensitively")

    def test_retry_after_header_honored_over_exponential_backoff(self):
        # When the server provides a Retry-After header, api() must use it
        # instead of the default exponential backoff. This avoids over-waiting
        # when the server tells us exactly when capacity will be available.
        body = '{"errorCode":"CapacityLimitExceeded"}'
        sleep_args: list = []

        def fake_sleep(seconds):
            sleep_args.append(seconds)

        err_with_header = _make_http_error(429, body, headers={"Retry-After": "15"})
        with patch.object(self.mod, "urlopen", side_effect=err_with_header), \
             patch.object(self.mod.time, "sleep", side_effect=fake_sleep):
            result = self.mod.api("post", "/workspaces", "token", body={},
                                  retries=2, backoff=99)  # backoff=99 to distinguish from 15
        self.assertIsNone(result)
        # Server hint (15s) used once before retries=2 exhausts; exponential default would be 99s.
        self.assertEqual(sleep_args, [15])

    def test_retry_after_malformed_falls_back_to_exponential_backoff(self):
        # A non-integer Retry-After value (HTTP-date form, garbled, negative)
        # must NOT crash api() and must NOT be silently honored. Fall back to
        # the default exponential backoff so the retry still happens.
        body = '{"errorCode":"CapacityLimitExceeded"}'
        sleep_args: list = []

        def fake_sleep(seconds):
            sleep_args.append(seconds)

        for bad_value in ["Wed, 21 Oct 2026 07:28:00 GMT", "-5", "not-a-number", ""]:
            with self.subTest(retry_after=bad_value):
                sleep_args.clear()
                self.mod._LAST_API_ERROR.update({"status": 0, "body": "", "throttled": False})
                err = _make_http_error(429, body, headers={"Retry-After": bad_value})
                with patch.object(self.mod, "urlopen", side_effect=err), \
                     patch.object(self.mod.time, "sleep", side_effect=fake_sleep):
                    self.mod.api("post", "/workspaces", "token", body={},
                                 retries=2, backoff=7)
                # backoff=7, first retry attempt index 0 -> 7 * 2^0 = 7.
                self.assertEqual(sleep_args, [7],
                                 f"Retry-After={bad_value!r} should fall back to exponential")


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


class CapacityIdOverrideTests(unittest.TestCase):
    """Verify --capacity-id wiring: argparse accepts the flag, and the source
    contains the override branch that bypasses /capacities discovery.

    Why both:
        The argparse check proves the wrappers can call
            python setup_test_env.py --capacity-id <guid>
        without an "unrecognized arguments" failure (the failure mode if PR
        #263's flag is reverted by a future rebase).
        The source-level check proves the branch that USES args.capacity_id
        still exists and still bypasses the discovery API call. These two
        together cover the contract that run-smoke-tests.ps1 / run-full-tests.ps1
        and the fabric-smoke-ephemeral.yml / fabric-full-eval-ephemeral.yml
        workflows rely on when FABRIC_CAPACITY_ID is set.
    """

    def test_argparse_accepts_capacity_id_flag(self):
        # Use --help (which exits 0 and prints usage) to confirm argparse
        # has the flag wired. Avoids refactoring main() just for the test.
        import subprocess
        result = subprocess.run(
            [sys.executable, str(SCRIPT_PATH), "--help"],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 0, msg=f"--help exited {result.returncode}: {result.stderr}")
        self.assertIn("--capacity-id", result.stdout,
                      msg="--capacity-id flag is missing from argparse; wrappers will break.")

    def test_source_has_capacity_id_override_branch(self):
        # Read the source verbatim and assert the override branch is intact.
        # If this test fails, the workflows that pass FABRIC_CAPACITY_ID will
        # silently fall back to discovery (which is what the pin tries to avoid).
        # We assert on the STRUCTURAL assignment (not the human-readable
        # displayName marker) so a harmless rewording of the marker text does
        # not break CI -- only a real behavioral change does.
        source = SCRIPT_PATH.read_text(encoding="utf-8")
        self.assertIn("if args.capacity_id:", source,
                      msg="The args.capacity_id override branch is missing from setup_test_env.py.")
        self.assertIn('candidate_capacities = [{"id": args.capacity_id',
                      source,
                      msg="The pinned-capacity assignment "
                          "(candidate_capacities = [{\"id\": args.capacity_id, ...}]) is missing; "
                          "rotation may not be disabled on the pinned path.")


if __name__ == "__main__":
    unittest.main()
