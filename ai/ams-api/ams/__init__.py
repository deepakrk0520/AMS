"""AI AMS. The subscribers are loaded here, so that every program (API, worker, scripts) has them."""

import ams.audit.service
import ams.integrations.delivery
import ams.notifications.service
import ams.remediation.models  # noqa: F401
