#!/usr/bin/env python3
"""Builds the audit of the live n8n server from two read-only snapshots taken on 8 Dec 2026:
workflows_list.json (n8n connector: id, name, active, description, tags, MCP access) and the
folder map below (n8n editor list: which folder each workflow sits in). No workflow content is read."""
import csv, json, re, collections
FOLDERS = {  # id -> path
 "tiKPLzNWHExybCRd": "Instagram", "6vC1Mx1oJzy9nSfN": "job-search", "XLZe53MzdPyGNGOT": "Miraya",
 "BxId3JwAzXPIMUoO": "Miraya / Personal Brand", "4reki1fDNWWUA6A7": "Miraya / Shared", "Z48QJVtcgJ5TwQx4": "Miraya / Reply",
 "f57M7KRmWi1Rvs7Z": "Miraya / Creators", "DZdmgjUpyBnmzKDs": "Miraya / Leads", "YIzOHf9vPMU7O0Ve": "Miraya / Image prompts",
 "7PaOjxqzdO9w8YKj": "Miraya / AI Video", "aWBtqmRROCk7nQbV": "GoServe", "wC7zQ6c96bg1HGEd": "GoServe / Prod",
 "kpPseoFCnP932IoT": "GoServe / Dev", "5B9IRd7QVJdjDgHO": "Productivity", "9OM1A55dtXzyx4tr": "Productivity / Lead Management",
 "0elSNCF4o6l78DKy": "Productivity / Email management", "62a9LhwGNyoYYeAu": "Referrals", "7KIYPwJ1YfCgEAP7": "Referrals / Analytics",
 "vuF7b1kcjGbMJn4V": "Referrals / Ingestion Related", "co0g0RT3LVg2qNuf": "Referrals / Candidate Related",
 "WLV8ffT7U1YTGecH": "Referrals / Job Related", "jdgF5piitwGmjydr": "Referrals / Job Related / Navii",
 "HybwtSAbBjDk9BJp": "Referrals / Job Related / Amex", "kbCv7GLfRhcu3MFD": "LinkedIn", "OvbpxUDOs4cuxJaH": "Dwelo",
 "NiSgYRweEqw9y79j": "Kuiklo", "root": "(no folder)",
}
IN_FOLDER = {
 "0elSNCF4o6l78DKy": "hIF9AZZeTy0fc5C7,tfIBxPYGWDhbsZf6",
 "4reki1fDNWWUA6A7": "QmI7dbyo8CLDAoMR",
 "5B9IRd7QVJdjDgHO": "4IPuXWpbxLdq7UH4,9acOtP0onyFvTvCx",
 "6vC1Mx1oJzy9nSfN": "RKXCjPHl0hEjvXxZ,sLNAqlw3VsRQ3bUz,KHVUVKszZsxguMiX,kzcEuPEUxlSTahwx,m2eG2pftqyW9SdR2,HTtreR9foihGaWXg,n6XeBFKNoghiCn0J,h60SQuYmsqJLpxa7,qpqc4NoRJGW29Lws,4WXRXFPB5XDfn74T,ANmtKWd6EarcWpIK,TTycb8FykCkQ3zUW,eOf3EWhSMFEhoSpr,idJAlFfNbCgtg871,f2IPQcOmPbVZbHp0,BpMolT522TPK23w9,K7qnEefW3yyowBUh,jANg6x5mnM0k2KV1,JBC9WZPGRcXsMwGD,dFKGW7PEfEhJuKNu,1ZXbayqSYzBZ8jIs,4DcJmIO58tIyHm7e,LEHklCXEUXCbrtfN,4Eal8c7Db0xvs4Zz,WRQgxs3zCI0MhrnM,rB6EK3GuS84uY9Ua,vxVCRRufYTh4LlQp,mQJXhfOnlurF7onR,t0BUfjGwdVrbT6eJ,9Y8BOycLvmBjMg96,Yj27iomOxkPD8ZSV,rtfiPiJsWnvG2vSC,ZQBOyExgBUGskR0G,AkGgYb1Q7rweBQ56,iAoIPohbUJoptXmL,IKTmVUwv4DNW9QYD",
 "7KIYPwJ1YfCgEAP7": "xzXwS8r1IfRWw8TC,5yFtOci6x8Z3NtCJ,BLe0gaiB6ovudpFx,uLo00QAvtXcpaFM8",
 "7PaOjxqzdO9w8YKj": "fE7hTI89O9yLrPpi,720uJxMFLvo6WQiB,hfJdwlQf2LmblV9R,LdfbTLrkoey1jQGZ,90LPAdIKsr54XwVZ,LdBHCzNaA9ONRt35,b215qb2PQRnISpqG,XJsNYYLrhzCwfMB9,1XZTW4GSVdIryGzR,2ZW1nd2PuzkWnrlr",
 "9OM1A55dtXzyx4tr": "7lnmDoVGuKjRKi5H,fij37glSFpd4s17G,l6CU4TcadPMOXxNC,1EfOcyxWrPb7apOV,0B9EtbTmVLdj1tVI,cNGnjuJiaqDqRgHu,KCsepTCCfISOOxMp,gQhIRoLjX5tZrmai",
 "BxId3JwAzXPIMUoO": "pw7LZqdLzYKyhX1o,xxr568fqW71vBLeW,JOvnRKyqmt6jJmzk,wge1FKhZX6SsJE4H,0jsbwHC9HXKJoVHZ,l3UleR71KI790TEn,rnMQflMOA1KUXRes,JX1dKmQwy2GlXUvo",
 "DZdmgjUpyBnmzKDs": "8n8uZRpVIj6450Hi,x24lxKwvmgEwJo6O",
 "HybwtSAbBjDk9BJp": "6Pg2zr7cy6YLicMw,IA5AagR8zIRPddxJ,MtHsTFhPPi7XYgLm,lbFmG7mJ28Spaoxu,sHnyfl7q5mvfEwmr,1jJPHpCa8g7L9AMi,hZiv5Gh94oiJc3lO",
 "NiSgYRweEqw9y79j": "qAUgmP8Q7cvciLX9",
 "YIzOHf9vPMU7O0Ve": "4yC6VitJALxMQxg6",
 "Z48QJVtcgJ5TwQx4": "U6zoqqOycVzi53rG",
 "aWBtqmRROCk7nQbV": "8NE05ItmlmkF6Kij,HxKp1N4qgx1mOwVd,6VTZ00am4iRxQ1n4,eNZDn6Xe1aERK81k,Nt4W8YPJakoZkO49,AtaUVWP4F7fXUJmU,DnR9rLaF2zW2A64O,93wsIxGpGIWdBV5g,k7tG9fCP3s03zVEY,cFceR8QcGbECUHmb,SykRbwQfqnITKreP,e7JO2DXY8KYttsoe",
 "co0g0RT3LVg2qNuf": "UXdzUXDe9DzPJOAf,TdqOaP51B08P5hzg,CHlyGw5fdiBogqxW,jS3FGHWLTjlotgYV,GruhvvnFE4mPV4aK,d0rI2lxqZHgAqbJ9,JmV3niatmJiOgbmY,Z9KqWpMrupmWgyAi,J6q9LjBv1vR5kmpj,2xsWOoZL8VQ1LXRV",
 "f57M7KRmWi1Rvs7Z": "loJhfFkOMKkHgg0X",
 "jdgF5piitwGmjydr": "VGnH0ATr5UgB2NS6,u9esybaBfgAqprta,pypekkDZfQa1xxZl,Cyv12RxcVswMQihV,NtlDxmsy1rb5JPiA",
 "kbCv7GLfRhcu3MFD": "uiKA54V6gWkhQ69W,DAT0ujrLdh6382cn,ken5xOLB1OnOozlv,1idzvAfD3pUHN6tB,2wRi6nK3GARAHRW7",
 "kpPseoFCnP932IoT": "5KsaGPxrK7C6dclu,exNRXw68gBW7B9OD,l5yCWExn5hQMqzNN,Pjn0CvyYwcKJUXhw,4Qb0pB031ky91IKK,RqjujaDaJSz0rSz7,pH12pWtoV0R2CtjE,waOKwiTQNQWh96EW,Qm0DJH1kjt0xyKgZ,gxHYNNUXFj66EZlR,3XoyH90g0UxdfoUn,O93DzZ1fjBEUxHVd,NC9bDqmbuTXgrEJJ,7vbXKSoAlNutH9Y4,ZOWAGbJv5hR1MDAe,B0MaX7Sa6PaTVf81,odx6zXlMhMh74JLw,H9dl1O5HenAQ3sRm",
 "root": "s67Ymbk6QdrcHJmP,Y9c7zv5mNCrASyCn,F2sFJZ8pdu82HMiP,LYLgicto0G8PVlwQ,baAP1IPTM256aroC,TuANW7nqAuPVxcGk",
 "tiKPLzNWHExybCRd": "jLo7TyIhME21acQg,FJnYXCYwQL6WkpiU,FZxlrysQa8XSiTh8,9qrGFEtdmHLkZmEi,MXqlBnLqEOjNr2uy,h6hMA8DBKYV3YzZR,9Uu8stvVDTbmVC0W,wDgJgSIDlGUYoL41,V2yfA1BKsujI1WYW,rDcEmKZXw3lzZMPl",
 "vuF7b1kcjGbMJn4V": "wuucwVIdKKKYWqk4,ip5dWALGkKqXqXR5,2OnAvzoKYnanjxDH,43YufuhjuBX4QHLZ",
 "wC7zQ6c96bg1HGEd": "Tc0P8KJ9Bvhb9k2g,iIc3DLu42UYpBEv4,3GtSWAMVcOzYXlJs,WpYOETtn7F9qz1rM,Y73A4NHIzQ3Q6EIL,v8G786W0HQuOxpA1,BnOe1dkJC95H8d3y,83vMYUxODbo94Xgt,fFMtr5X8qn7OrBSV,2uFtzmxVtJoLiPie,OH2iK8yxFNMkFkKf,5tHREJgfnOHjOExW,i6MABpuUTPoP1Lo6,2WJNspPzlcBmpK8W,qGuaCxJVmNPtARSp,KimQufHgcrfhKCbQ,MrWTWPznKklgZ91B,P6qQjJmXYSzmWLYP,gNgUxCI9r237kryU,W5C9krtPoDayIQnl,sCi8ErRuoNiH2gUs,BPR1TKBE1FWwy9ar,htJ5f9LJl3vuaKvV,JgAdUjVWidnssE7j,RjhAihaSgHRmnSvR,RO0MyoOdnqBldEQw,lVF1ZNGo5NPl5mFF",
}
PROJECT_TAG = [("GoServe", "🍔 GoServe"), ("Miraya", "Miraya"), ("Referrals", "Referrals"), ("job-search", "Job Search"),
               ("Instagram", "Instagram"), ("LinkedIn", "LinkedIn"), ("Productivity / Lead Management", "Lead Engine"),
               ("Productivity", "Productivity"), ("Kuiklo", "Kuiklo")]
def role(name):
    if re.search(r"\bERR\b|Error Alert|-E0\b", name): return "ERROR"
    if re.search(r"\bSUB\b|-S\d+\b|\bSW-\d", name): return "SUB"
    if re.search(r"\bMAIN\b|-M\d+\b|\bMW-\d|^INSTA-\d|^CREATOR-\d", name): return "MAIN"
    if re.search(r"^Tool\b", name): return "TOOL"
    return "?"
def main():
    wfs = json.load(open("workflows_list.json"))
    where = {i: f for f, ids in IN_FOLDER.items() for i in ids.split(",")}
    assert len(where) == len(wfs) == 181 and all(w["id"] in where for w in wfs), (len(where), len(wfs))
    rows = []
    for w in sorted(wfs, key=lambda w: (FOLDERS[where[w["id"]]], w["name"])):
        path = FOLDERS[where[w["id"]]]
        ptag = next((t for p, t in PROJECT_TAG if path.startswith(p)), "?")
        if path == "(no folder)" and w["name"].startswith("INSTA"): ptag = "Instagram"
        tags = [ptag, role(w["name"])]
        if path.startswith("GoServe"): tags.append("PROD" if w["name"].endswith("PROD") else "DEV")
        note = ""
        if path == "(no folder)": note = "LOOSE: move to Instagram" if w["name"].startswith("INSTA") else "LOOSE: owner to decide"
        if path == "GoServe" : note = "DEV copy sitting outside Dev"
        rows.append({"id": w["id"], "name": w["name"], "folder": path, "active": "yes" if w["active"] else "no",
                     "description": "yes" if w["description"] else "MISSING", "tags_now": ", ".join(t["name"] for t in w["tags"]) or "none",
                     "tags_proposed": ", ".join(tags), "connector_access": "yes" if w["availableInMCP"] else "no", "note": note})
    with open("workflows_audit.csv", "w", newline="") as f:
        cw = csv.DictWriter(f, fieldnames=list(rows[0])); cw.writeheader(); cw.writerows(rows)
    by = collections.OrderedDict()
    for r in rows:
        b = by.setdefault(r["folder"], {"n": 0, "active": 0, "access": 0}); b["n"] += 1; b["active"] += r["active"] == "yes"; b["access"] += r["connector_access"] == "yes"
    for k, b in by.items(): print(f"{k:38} {b['n']:>3} workflows  {b['active']:>3} active  {b['access']:>2} open to connector")
    print("role unknown:", [r["name"] for r in rows if "?" in r["tags_proposed"]])
    print("empty folders:", [p for i, p in FOLDERS.items() if i not in IN_FOLDER])
if __name__ == "__main__":
    main()
