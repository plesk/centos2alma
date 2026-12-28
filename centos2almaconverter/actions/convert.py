# Copyright 1999 - 2026. Plesk International GmbH. All rights reserved.
from pleskdistup import actions as common_actions
from pleskdistup.common import action, leapp_configs, systemd, util

import os
import subprocess


class DoCentos2AlmaConvert(action.ActiveAction):
    LEAPP_RESUME_SERVICE = "leapp_resume.service"
    leapp_ovl_size: int

    def __init__(self, leapp_ovl_size: int = 4096):
        self.name = "doing the conversion"
        self.leapp_ovl_size = leapp_ovl_size

    def _prepare_action(self) -> action.ActionResult:
        env_vars = os.environ.copy()
        env_vars["LEAPP_OVL_SIZE"] = str(self.leapp_ovl_size)

        try:
            util.log_outputs_check_call(["/usr/bin/leapp", "preupgrade"], collect_return_stdout=False, env=env_vars)
        except subprocess.CalledProcessError as e:
            inhibitors = leapp_configs.extract_leapp_report_inhibitors()
            if inhibitors:
                raise common_actions.LeappPreupgradeRisksPreventedException(inhibitors, e)
            else:
                raise e

        util.log_outputs_check_call(["/usr/bin/leapp", "upgrade"], collect_return_stdout=False, env=env_vars)
        return action.ActionResult()

    def _post_action(self) -> action.ActionResult:
        leapp_py3_utility = "/root/tmp_leapp_py3/leapp3"

        # We don't want LEAPP_RESUME_SERVICE will be started in the middle of finishing stage because it
        # could break our normal flow. So we need to prevent systemd from starting it and call directly
        if systemd.is_service_exists(self.LEAPP_RESUME_SERVICE):
            systemd.disable_services([self.LEAPP_RESUME_SERVICE])
            if os.path.exists(leapp_py3_utility):
                util.logged_check_call([leapp_py3_utility, "upgrade", "--resume"])
        return action.ActionResult()

    def _revert_action(self) -> action.ActionResult:
        return action.ActionResult()

    def estimate_prepare_time(self) -> int:
        return 25 * 60
