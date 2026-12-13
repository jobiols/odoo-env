"""argparse-level tests for the oe CLI (--org flag and -i CLIENT metavar).

Covers REQ-INSTALL-009 (organization flag) and the -i metavar change.
"""

import contextlib
import io
import sys
import unittest
from unittest.mock import patch

from odoo_env.oe import parse_args


class TestParseArgs(unittest.TestCase):
    """Tests for parse_args() handling of --org and -i."""

    def test_org_flag_parsed(self):
        with patch.object(sys, "argv", ["oe", "--org", "acme-org"]):
            args = parse_args()
        self.assertEqual(args.org, "acme-org")

    def test_install_name_parsed(self):
        with patch.object(sys, "argv", ["oe", "-i", "labutic"]):
            args = parse_args()
        self.assertEqual(args.install, "labutic")

    def test_help_shows_client_metavar_and_org(self):
        buf = io.StringIO()
        with patch.object(sys, "argv", ["oe", "--help"]):
            with contextlib.redirect_stdout(buf):
                with self.assertRaises(SystemExit):
                    parse_args()
        out = buf.getvalue()
        self.assertIn("CLIENT", out)
        self.assertIn("--org", out)
        self.assertNotIn("REPO_URL", out)

    def test_long_option_abbreviation_is_rejected(self):
        """Issue #141: `oe --r` must not expand to `--restore`."""
        err = io.StringIO()
        with (
            patch.object(sys, "argv", ["oe", "--r"]),
            contextlib.redirect_stderr(err),
            self.assertRaises(SystemExit) as ctx,
        ):
            parse_args()
        self.assertEqual(ctx.exception.code, 2)
        self.assertIn("unrecognized arguments: --r", err.getvalue())

    def test_short_run_option_still_parsed(self):
        with patch.object(sys, "argv", ["oe", "-r"]):
            args = parse_args()
        self.assertTrue(args.run_cli)
        self.assertFalse(args.restore)

    def test_full_restore_option_still_parsed(self):
        with patch.object(sys, "argv", ["oe", "--restore"]):
            args = parse_args()
        self.assertTrue(args.restore)
        self.assertFalse(args.yes)

    def test_yes_flag_parsed(self):
        for flag in ("-y", "--yes"):
            with patch.object(sys, "argv", ["oe", "--restore", flag]):
                args = parse_args()
            self.assertTrue(args.yes)


if __name__ == "__main__":
    unittest.main()
