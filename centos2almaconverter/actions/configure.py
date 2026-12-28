# Copyright 1999 - 2026. Plesk International GmbH. All rights reserved.
import os

from pleskdistup.common import action, leapp_configs, files


class LeapReposConfiguration(action.ActiveAction):

    def __init__(self):
        self.name = "map plesk repositories for leapp"

    def _prepare_action(self) -> action.ActionResult:
        repofiles = files.find_files_case_insensitive("/etc/yum.repos.d", ["plesk*.repo", "epel.repo"])

        leapp_configs.add_repositories_mapping(repofiles, ignore=[
            "PLESK_17_PHP52", "PLESK_17_PHP53", "PLESK_17_PHP54", "PLESK_17_PHP55",
        ])
        return action.ActionResult()

    def _post_action(self) -> action.ActionResult:
        # Since only leap related files should be changed, there is nothing to do after on finishing stage
        return action.ActionResult()

    def _revert_action(self) -> action.ActionResult:
        return action.ActionResult()


class LeapChoicesConfiguration(action.ActiveAction):

    def __init__(self):
        self.name = "configure leapp user choices"
        self.answer_file_path = "/var/log/leapp/answerfile.userchoices"

    def _prepare_action(self) -> action.ActionResult:
        try:
            with open(self.answer_file_path, 'w') as usercoise:
                usercoise.write("[remove_pam_pkcs11_module_check]\nconfirm = True\n")
        except FileNotFoundError:
            raise RuntimeError("Unable to create the leapp user answer file '{}'. Likely the script does not have "
                               "sufficient permissions to write in this directory. Please run the script as root "
                               "and use `setenforce 0` to disable selinux".format(self.answer_file_path))

        return action.ActionResult()

    def _post_action(self) -> action.ActionResult:
        if os.path.exists(self.answer_file_path):
            os.unlink(self.answer_file_path)
        return action.ActionResult()

    def _revert_action(self) -> action.ActionResult:
        return action.ActionResult()
