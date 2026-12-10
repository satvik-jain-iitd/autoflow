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

SYSTEM_FOLDERS = [  # (folder key, folder name, parent key) for install.py
    ("sal2", "SAL2 First Meeting Booked", "sales"),
    ("sal3", "SAL3 Follow-up of Quiet Leads", "sales"),
    ("sup3", "SUP3 Reminders and Rescheduling", "support"),
    ("fin1", "FIN1 Overdue Invoices Chased", "finance"),
    ("fin3", "FIN3 Missing Documents Chased", "finance"),
    ("ops2", "OPS2 Customer Onboarding", "operations"),
]
FOLDER_OF = {"Blueprint / SAL-2 First Meeting Booked": "sal2", "Blueprint / SAL-3 Follow-up of Quiet Leads": "sal3",
             "Blueprint / SUP-3 Reminders and Rescheduling": "sup3",
             "Blueprint / FIN-1 Overdue Invoices Chased": "fin1",
             "Blueprint / FIN-3 Missing Documents Chased": "fin3",
             "Blueprint / OPS-2 Customer Onboarding": "ops2"}


def build_all(base):
    return sal2.build_sal2(base) + sal3.build_sal3(base) + sup3.build_sup3(base, sal2.BOOKING) + fin1.build_fin1(base) + fin3.build_fin3(base) + ops2.build_ops2(base)
