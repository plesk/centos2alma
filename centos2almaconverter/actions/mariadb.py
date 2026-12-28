# Copyright 1999 - 2026. Plesk International GmbH. All rights reserved.
import os

from pleskdistup.common import action, leapp_configs, files, log, mariadb, rpm, util


MARIADB_VERSION_ON_ALMA = mariadb.MariaDBVersion("10.3.39")
KNOWN_MARIADB_REPO_FILES = [
    "mariadb.repo",
    "mariadb10.repo",
    "cl-mysql.repo",
]


class UpdateModernMariadb(action.ActiveAction):
    def __init__(self):
        self.name = "update modern mariadb"

    def _is_required(self) -> bool:
        return mariadb.is_mariadb_installed() and mariadb.get_installed_mariadb_version() > MARIADB_VERSION_ON_ALMA

    def _prepare_action(self) -> action.ActionResult:
        repofiles = files.find_files_case_insensitive("/etc/yum.repos.d", KNOWN_MARIADB_REPO_FILES)
        if len(repofiles) == 0:
            raise Exception("Mariadb installed from unknown repository. Please check the '{}' file is present".format("/etc/yum.repos.d/mariadb.repo"))

        log.debug("Add MariaDB repository files '{}' mapping into leapp vendor directory".format(repofiles[0]))
        for repofile in repofiles:
            leapp_configs.create_leapp_vendor_repository_adoption(repofile, leapp_conf_format_version="1.2.1")

        log.debug("Set repository mapping in the leapp configuration file")
        leapp_configs.set_package_repository("mariadb", "alma-mariadb")

        return action.ActionResult()

    def _post_action(self) -> action.ActionResult:
        repofiles = files.find_files_case_insensitive("/etc/yum.repos.d", KNOWN_MARIADB_REPO_FILES)
        if len(repofiles) == 0:
            return action.ActionResult()

        for repofile in repofiles:
            leapp_configs.adopt_repositories(repofile)

        repo = [repo for repo in rpm.extract_repodata(repofiles[0])][0]

        rpm.remove_packages(rpm.filter_installed_packages(["MariaDB-client",
                                                           "MariaDB-client-compat",
                                                           "MariaDB-compat",
                                                           "MariaDB-common",
                                                           "MariaDB-server",
                                                           "MariaDB-server-compat",
                                                           "MariaDB-shared"]))
        rpm.install_packages(["MariaDB-client", "MariaDB-server"], repository=repo.id)
        return action.ActionResult()

    def _revert_action(self) -> action.ActionResult:
        return action.ActionResult()

    def estimate_prepare_time(self) -> int:
        return 30

    def estimate_post_time(self) -> int:
        return 60


class UpdateMariadbDatabase(action.ActiveAction):
    def __init__(self):
        self.name = "updating mariadb databases"

    def _is_required(self) -> bool:
        return mariadb.is_mariadb_installed() and not mariadb.get_installed_mariadb_version() > MARIADB_VERSION_ON_ALMA

    def _prepare_action(self) -> action.ActionResult:
        rpm.remove_packages(rpm.filter_installed_packages(["MariaDB-client",
                                                           "MariaDB-client-compat",
                                                           "MariaDB-compat",
                                                           "MariaDB-common",
                                                           "MariaDB-server",
                                                           "MariaDB-server-compat",
                                                           "MariaDB-shared"]))
        return action.ActionResult()

    def _post_action(self) -> action.ActionResult:
        # Leapp is not remove non-standard MariaDB-client package. But since we have updated
        # mariadb to 10.3.35 old client is not relevant anymore. So we have to switch to new client.
        # On the other hand we want to be sure AlmaLinux mariadb-server installed as well
        for repofile in files.find_files_case_insensitive("/etc/yum.repos.d", KNOWN_MARIADB_REPO_FILES):
            files.backup_file(repofile)
            os.unlink(repofile)

        rpm.remove_packages(rpm.filter_installed_packages(["MariaDB-client",
                                                           "MariaDB-client-compat",
                                                           "MariaDB-compat",
                                                           "MariaDB-common",
                                                           "MariaDB-server",
                                                           "MariaDB-server-compat",
                                                           "MariaDB-shared"]))
        rpm.install_packages(["mariadb", "mariadb-server"])

        # We should be sure mariadb is started, otherwise restore woulden't work
        util.logged_check_call(["/usr/bin/systemctl", "start", "mariadb"])

        with open('/etc/psa/.psa.shadow', 'r') as shadowfile:
            shadowdata = shadowfile.readline().rstrip()
            util.logged_check_call(["/usr/bin/mysql_upgrade", "-uadmin"], env={**os.environ, "MYSQL_PWD": shadowdata})
        # Also find a way to drop cookies, because it will ruin your day
        # We have to delete it once again, because leapp going to install it in scope of conversion process,
        # but without right configs
        return action.ActionResult()

    def _revert_action(self) -> action.ActionResult:
        return action.ActionResult()

    def estimate_post_time(self):
        return 2 * 60
