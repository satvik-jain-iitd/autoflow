"""
systems.py - every pillar system after SAL-1, in build order (TUC sheet v1, 11 Dec 2026).
build.py imports this module when it exists.
"""
import sal2
import sal3
import sup3
import fin1
import fin3
import ops2
import sup2
import sup1
import sup5
import fin5
import fin2
import sup4
import fin4
import ops1
import sal4
import ops3
import ops4
import ops5
import mkt3
import mkt2
import mkt5
import mkt4
import mkt1
import sal5

SYSTEM_FOLDERS = [  # (folder key, folder name, parent key) for install.py
    ("sal2", "SAL2 First Meeting Booked", "sales"),
    ("sal3", "SAL3 Follow-up of Quiet Leads", "sales"),
    ("sup3", "SUP3 Reminders and Rescheduling", "support"),
    ("fin1", "FIN1 Overdue Invoices Chased", "finance"),
    ("fin3", "FIN3 Missing Documents Chased", "finance"),
    ("ops2", "OPS2 Customer Onboarding", "operations"),
    ("sup2", "SUP2 Messages Sorted and Routed", "support"),
    ("sup1", "SUP1 Status Questions Answered", "support"),
    ("sup5", "SUP5 Feedback and Reviews", "support"),
    ("fin5", "FIN5 Deadlines Tracked", "finance"),
    ("fin2", "FIN2 Bills Entered", "finance"),
    ("sup4", "SUP4 Returns and Refunds Checked", "support"),
    ("fin4", "FIN4 Payments Matched", "finance"),
    ("ops1", "OPS1 Tools Kept in Sync", "operations"),
    ("sal4", "SAL4 Quotes and Proposals", "sales"),
    ("ops3", "OPS3 Orders to Fulfilment", "operations"),
    ("ops4", "OPS4 Scheduling and Dispatch", "operations"),
    ("ops5", "OPS5 Hiring Shortlist", "operations"),
    ("mkt3", "MKT3 Brand Check", "marketing"),
    ("mkt2", "MKT2 Posts Scheduled", "marketing"),
    ("mkt5", "MKT5 Performance Report", "marketing"),
    ("mkt4", "MKT4 Newsletter Drafted", "marketing"),
    ("mkt1", "MKT1 Recordings into Posts", "marketing"),
    ("sal5", "SAL5 Outbound", "sales"),
]
FOLDER_OF = {"Blueprint / SAL-2 First Meeting Booked": "sal2", "Blueprint / SAL-3 Follow-up of Quiet Leads": "sal3",
             "Blueprint / SUP-3 Reminders and Rescheduling": "sup3",
             "Blueprint / FIN-1 Overdue Invoices Chased": "fin1",
             "Blueprint / FIN-3 Missing Documents Chased": "fin3",
             "Blueprint / OPS-2 Customer Onboarding": "ops2",
             "Blueprint / SUP-2 Messages Sorted and Routed": "sup2",
             "Blueprint / SUP-1 Status Questions Answered": "sup1",
             "Blueprint / SUP-5 Feedback and Reviews": "sup5",
             "Blueprint / FIN-5 Deadlines Tracked": "fin5",
             "Blueprint / FIN-2 Bills Entered": "fin2",
             "Blueprint / SUP-4 Returns and Refunds Checked": "sup4",
             "Blueprint / FIN-4 Payments Matched": "fin4",
             "Blueprint / OPS-1 Tools Kept in Sync": "ops1",
             "Blueprint / SAL-4 Quotes and Proposals": "sal4",
             "Blueprint / OPS-3 Orders to Fulfilment": "ops3",
             "Blueprint / OPS-4 Scheduling and Dispatch": "ops4",
             "Blueprint / OPS-5 Hiring Shortlist": "ops5",
             "Blueprint / MKT-3 Brand Check": "mkt3",
             "Blueprint / MKT-2 Posts Scheduled": "mkt2",
             "Blueprint / MKT-5 Performance Report": "mkt5",
             "Blueprint / MKT-4 Newsletter Drafted": "mkt4",
             "Blueprint / MKT-1 Recordings into Posts": "mkt1",
             "Blueprint / SAL-5 Outbound": "sal5"}


def build_all(base):
    # SUP-1 and SUP-4 before SUP-2: SUP-2 calls their SUBs, so their ids must exist first.
    return sal2.build_sal2(base) + sal3.build_sal3(base) + sup3.build_sup3(base, sal2.BOOKING) + fin1.build_fin1(base) + fin3.build_fin3(base) + ops2.build_ops2(base) + sup1.build_sup1(base) + sup4.build_sup4(base) + sup2.build_sup2(base) + sup5.build_sup5(base, sup2.TRIAGE) + fin5.build_fin5(base) + fin2.build_fin2(base) + fin4.build_fin4(base) + ops1.build_ops1(base) + sal4.build_sal4(base) + ops3.build_ops3(base) + ops4.build_ops4(base) + ops5.build_ops5(base) + mkt3.build_mkt3(base) + mkt2.build_mkt2(base) + mkt5.build_mkt5(base) + mkt4.build_mkt4(base) + mkt1.build_mkt1(base) + sal5.build_sal5(base)
