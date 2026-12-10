"""
systems.py - every pillar system after SAL-1, in build order (TUC sheet v1, 11 Dec 2026).
build.py imports this module when it exists.
"""
import sal2
import sal3

SYSTEM_FOLDERS = [  # (folder key, folder name, parent key) for install.py
    ("sal2", "SAL2 First Meeting Booked", "sales"),
    ("sal3", "SAL3 Follow-up of Quiet Leads", "sales"),
]
FOLDER_OF = {"Blueprint / SAL-2 First Meeting Booked": "sal2", "Blueprint / SAL-3 Follow-up of Quiet Leads": "sal3"}


def build_all(base):
    return sal2.build_sal2(base) + sal3.build_sal3(base)
