from datetime import datetime, timezone
import logging
from core.models import Application
from layers.layer1_eligibility.scheme_db import SchemeDB
from layers.layer3_monitor.rti_filer import auto_file_rti

logger = logging.getLogger(__name__)

class SLATracker:
    def __init__(self, scheme_db: SchemeDB, db_session):
        self.scheme_db = scheme_db
        self.db_session = db_session
        
    def check_slas(self):
        """
        Queries all pending applications, checks days since submission against
        the scheme's SLA. If breached, triggers auto-RTI.
        """
        pending_apps = self.db_session.query(Application).filter(Application.status == "PENDING").all()
        now = datetime.now(timezone.utc)
        
        breached_count = 0
        for app in pending_apps:
             scheme = self.scheme_db.get_by_id(app.scheme_id)
             if not scheme:
                 continue
                 
             sla_days = scheme.get("processing_days_sla", 30)
             
             if not app.submitted_at:
                 continue
                 
             # Naive days calc, should handle business days in prod
             days_elapsed = (now - app.submitted_at).days
             
             if days_elapsed > sla_days:
                 logger.warning(f"Application {app.id} for scheme {app.scheme_id} breached SLA ({days_elapsed}/{sla_days} days). Filing RTI.")
                 app.status = "SLA_BREACHED"
                 auto_file_rti(app, scheme)
                 breached_count += 1
                 
        self.db_session.commit()
        logger.info(f"SLA Check complete. {breached_count} breaches found.")
        return breached_count
