#!/usr/bin/env python

import argparse
import sys

from odoo_env.__init__ import __version__
from odoo_env.config import OeConfig
from odoo_env.messages import OeError, msg
from odoo_env.odooenv import OdooEnv


def parse_args():

    # allow_abbrev=False: a typo like `--r` must not silently expand to
    # `--restore` (issue #141).
    parser = argparse.ArgumentParser(
        allow_abbrev=False,
        description=f"""
Odoo Environment Manager v{__version__} - by jeo Software <jorge.obiols@gmail.com>
""",
    )
    parser.add_argument(
        "-i",
        dest="install",
        nargs="?",
        const=True,
        metavar="CLIENT",
        help=(
            "Install environment / update repositories. With no value, repositories are "
            "taken from the manifest. Pass a CLIENT name to build the canonical repo URL "
            "git@github.com:<org>/cl-<client>.git for the first installation "
            "(e.g. oe -i labutic). Use CLIENT:VERSION to select a migrated branch, "
            "e.g. oe -i sama:17 clones cl-sama at branch 17.0 (:17 and :17.0 both work). "
            "A full git URL (git@... or https://...) is also accepted."
        ),
    )

    parser.add_argument(
        "--org",
        dest="org",
        help="Set the GitHub organization used to build canonical repo URLs "
        "(e.g. quilsoft-org). This parameter is persistent. Defaults to "
        "quilsoft-org when unset.",
    )

    parser.add_argument(
        "-R",
        dest="run_env",
        action="store_true",
        help="Run postgres, wdb and aeroo images (aeroo only for old odoo versions).",
    )

    parser.add_argument(
        "-p",
        dest="pull_images",
        action="store_true",
        help="Pull Images. Download all images declared in client manifest.",
    )

    parser.add_argument(
        "-w",
        dest="write_config",
        action="store_true",
        help="Create / Overwrite config file.",
    )

    parser.add_argument(
        "-r",
        dest="run_cli",
        action="store_true",
        help="Run odoo image",
    )

    parser.add_argument(
        "-S",
        dest="stop_env",
        action="store_true",
        help="Stop postgres, wdb and aeroo images.",
    )

    parser.add_argument(
        "-s", dest="stop_cli", action="store_true", help="Stop odoo image."
    )

    parser.add_argument(
        "-u",
        dest="update",
        action="store_true",
        help="Updates modules in the database. With no parameters, all modules "
        "are updated. Use -m list-modules to update only the specified modules "
        "Use -d databasename to update a database other than the default database.",
    )

    parser.add_argument(
        "-I",
        metavar="MODULE",
        dest="install_module",
        help="Install module(s) in the default database. Pass a module name "
        "or a comma-separated list (e.g. -I sale,stock). Modules already "
        "installed are updated (-u) instead of reinstalled. Optional: "
        "-d <database> to target a database other than the default "
        "([client]_prod).",
    )

    parser.add_argument(
        "-H",
        dest="server_help",
        action="store_true",
        help="Show odoo server help, it shows the help from the odoo image "
        "declared in the cliente manifest",
    )

    parser.add_argument(
        "-V",
        dest="version",
        action="store_true",
        help="Show version number and exit.",
    )

    parser.add_argument(
        "-Q",
        metavar="MODULES",
        dest="modules_to_test",
        help="Run the tests. Required parameters: list of modules to test "
        "separate by commas (without spaces) e.g. -Q sale,stock. "
        "Use -Q all to auto-discover and run every module with a tests/ "
        "directory in the current repository. "
        "Optional parameters: -d <database>; if omitted, the default "
        "[project]_test database will be used, "
        "NOTE: The database used for testing must be created with demo "
        "data and must have admin/admin credentials.",
    )

    parser.add_argument(
        "-c",
        dest="client",
        help="Set default client name. This parameter is persistent",
    )

    parser.add_argument(
        "-v",
        dest="verbose",
        action="store_true",
        help="Go verbose mode. Prints every command",
    )

    parser.add_argument(
        "-d",
        action="store",
        dest="database",
        help="Set default Database name. This option is persistent",
    )

    parser.add_argument(
        "-m",
        action="append",
        dest="module",
        help="Module to update. Used with -u (update) i.e. -m sale for "
        "updating sale module -m all for updating all modules. NOTE: if "
        "you perform -u without -m it asumes all modules",
    )

    parser.add_argument(
        "-f",
        action="append",
        dest="backup_file",
        help="Filename to restore. Used with --restore. To get the name of "
        "If ommited the newest file will be restored",
    )

    parser.add_argument(
        "--deploy-keys",
        action="store_true",
        help="Available only in production mode. It creates a pair of deploy keys for each private "
        "repository found in the manifest, lists the public keys for adding to the repositories.",
    )

    parser.add_argument(
        "--no-deactivate",
        action="store_true",
        help="No Deactivate database before restore. WARNING this command is "
        "deprecated",
    )

    parser.add_argument(
        "--debug",
        action="store_true",
        help="Set default environment mode to debug. This parameter is persistent.",
    )

    parser.add_argument(
        "--prod",
        action="store_true",
        help="Set default environment mode to production. This parameter is persistent.",
    )

    parser.add_argument(
        "--restore",
        action="store_true",
        help="Restore a backup into the client database. By default restores "
        "the newest .zip file found in backup_dir into the default database "
        "([client]_prod). Use -f to specify a particular backup file and "
        "-d to target a different database. The restored database is "
        "deactivated automatically unless --no-deactivate is passed. "
        "Asks for confirmation before overwriting the database; use -y to skip it.",
    )

    parser.add_argument(
        "-y",
        "--yes",
        action="store_true",
        help="Assume yes: skip the confirmation prompt of --restore. Required "
        "when running --restore without an interactive terminal (cron, scripts).",
    )

    parser.add_argument(
        "--create-test-db",
        action="store_true",
        help=(
            "Create a test database installing only the testable modules "
            "(those with a tests/ directory) of the current directory."
        ),
    )

    parser.add_argument(
        "--test-all",
        action="store_true",
        help="Run all module tests with coverage and enforce the coverage threshold.",
    )

    parser.add_argument(
        "--base-dir",
        dest="base_dir",
        help="Set the root directory where all client environments are stored "
        "(e.g. /odoo_ar/). Saved persistently in the config file; subsequent "
        "commands will use this value as the default until changed.",
    )

    return parser.parse_args()


def get_client():
    conf = OeConfig()
    client = conf.get_client()
    if not client:
        msg.err("No client configured. Use -c <client>.")
    return client


def main():
    args = parse_args()

    if args.version:
        # Nota: a futuro esto podria modelarse como un Command propio.
        msg.inf(f"oe version {__version__}")
        sys.exit()

    try:
        conf = OeConfig(args)
        conf.persist_config()
        conf.check_version()

        if (args.base_dir or args.org) and not any(
            [
                args.install,
                args.run_env,
                args.pull_images,
                args.write_config,
                args.run_cli,
                args.stop_env,
                args.stop_cli,
                args.update,
                args.install_module,
                args.deploy_keys,
                args.modules_to_test,
                args.server_help,
                args.restore,
                args.create_test_db,
                args.test_all,
            ]
        ):
            return

        oe = OdooEnv(args)
        commands = oe.build_commands()
        oe.execute(commands)
    except OeError:
        sys.exit(1)


if __name__ == "__main__":
    main()
