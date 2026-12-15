#!/usr/bin/env python3
"""
generate.py - 60 return and refund requests for SUP-4, the orders they refer to, and the policy answer key. Written before
any SUP-4 run. Also writes holdout.json: 20 more requests in other words, kept unseen until the last run.

Policy (settings.returns): returns 10 days from delivery, size exchange 15 days; innerwear, customised, clearance and gift
cards only for our own mistake; a photo for damage, a fault or a wrong item; a missing part is a partial refund; our own
mistake reported after 15 days goes to the manager; above Rs 5,000 the manager decides.
The answer key is written from that policy by hand, case by case (the 'why' of each case says the rule).
"""
import json
import os
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
IST = timezone(timedelta(hours=5, minutes=30))
NOW = datetime(2027, 3, 20, 12, 0, tzinfo=IST)

ITEMS = {
    "bedsheet": {"name": "Cotton bedsheet double", "category": "bedding", "price": 1450},
    "towel": {"name": "Bath towel set", "category": "bath", "price": 899},
    "curtain": {"name": "Blackout curtain pair", "category": "curtains", "price": 2199},
    "cushion": {"name": "Velvet cushion cover", "category": "cushions", "price": 499},
    "quilt": {"name": "Winter quilt king", "category": "bedding", "price": 6499},
    "rug": {"name": "Handwoven jute rug", "category": "rugs", "price": 7800},
    "nightwear": {"name": "Cotton nightwear set", "category": "innerwear", "price": 1199},
    "mono": {"name": "Monogrammed towel", "category": "customised", "price": 799},
    "clear": {"name": "Clearance table runner", "category": "clearance", "price": 349},
    "gift": {"name": "Gift card 2000", "category": "gift_card", "price": 2000},
    "mat": {"name": "Coir door mat", "category": "mats", "price": 399},
    "lamp": {"name": "Ceramic table lamp", "category": "lighting", "price": 1899},
}


def iso(t):
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def build(cases, prefix, start_no):
    orders, reqs = [], []
    for i, c in enumerate(cases):
        cid = f"{prefix}{i+1:02d}"
        email = c.get("email") or f"{cid.lower()}@example.com"
        no = c.get("order_no") or f"KH{start_no + i}"
        if not c.get("no_order"):
            items = [dict(ITEMS[k], qty=1) for k in c["items"]]
            status = c.get("status", "delivered")
            delivered = NOW - timedelta(days=c.get("days", 3), hours=3)
            orders.append({"record_key": no, "customer_email": email, "customer_name": c.get("name", "Priya"), "status": status,
                           "placed_at": iso(delivered - timedelta(days=4)), "delivered_at": iso(delivered) if status == "delivered" else "",
                           "items": json.dumps(items), "total": str(sum(x["price"] for x in items)), "updated_at": iso(delivered)})
            for extra in c.get("extra_orders", []):
                d2 = NOW - timedelta(days=extra, hours=5)
                orders.append({"record_key": f"KH{start_no + 500 + i}{extra}", "customer_email": email, "customer_name": c.get("name", "Priya"),
                               "status": "delivered", "placed_at": iso(d2 - timedelta(days=3)), "delivered_at": iso(d2),
                               "items": json.dumps([dict(ITEMS["mat"], qty=1)]), "total": "399", "updated_at": iso(d2)})
        text = c["text"].replace("{no}", no)
        reqs.append({"id": cid, "name": c.get("name", "Priya"), "email": email, "text": text, "photos": [{"name": "photo1.jpg"}] if c.get("photo") else [],
                     "minute": i * 3, "after_photo": c.get("after_photo"),
                     "key": {"next": c["next"], "rec": c.get("rec", ""), "code": c.get("code", ""), "exception": bool(c.get("exception")), "why": c["why"]}})
    return orders, reqs


MAIN = [
    # return and refund: changed mind or not needed, within 10 days
    dict(items=["bedsheet"], days=3, text="Hi, I would like to return order {no}. I changed my mind about the colour.", next="recommend", rec="return_refund", why="changed mind, day 3, returnable"),
    dict(items=["towel"], days=6, text="Please take back the towels from {no}, we don't need them any more.", next="recommend", rec="return_refund", why="not needed, day 6"),
    dict(items=["curtain"], days=9, text="Order {no}: ordered by mistake, please arrange a return and refund.", next="recommend", rec="return_refund", why="ordered by mistake, day 9"),
    dict(items=["cushion"], days=1, text="I don't like the cushion cover, can I return it? Order {no}", next="recommend", rec="return_refund", why="don't like, day 1"),
    dict(items=["lamp"], days=4, text="Hello, the lamp from order {no} is not needed anymore, I want my money back.", next="recommend", rec="return_refund", why="not needed, day 4"),
    dict(items=["mat"], days=8, text="Return request for {no}. Changed my mind.", next="recommend", rec="return_refund", why="changed mind, day 8"),
    # exchange for size, within 10 days
    dict(items=["bedsheet"], days=2, text="The bedsheet in {no} is too small for our bed. Can I exchange it for a king size?", next="recommend", rec="exchange", why="size, exchange asked, day 2"),
    dict(items=["curtain"], days=5, text="Curtains from {no} are too short. Please send a longer pair instead, exchange please.", next="recommend", rec="exchange", why="size, exchange asked, day 5"),
    dict(items=["quilt"], days=7, text="Quilt doesn't fit our bed, I'd like a smaller size. Order {no}", next="recommend", rec="exchange", exception=True, why="size, smaller size asked, day 7; Rs 6499 above the limit"),
    dict(items=["rug"], days=3, text="The rug from {no} is too big for the room. Can you swap it for a smaller size?", next="recommend", rec="exchange", exception=True, why="size, swap, day 3; Rs 7800 above the limit"),
    dict(items=["towel"], days=10, text="Order {no}: towels are too small, I want a bigger size instead.", next="recommend", rec="exchange", why="size, bigger size, day 10 (last day)"),
    # size, return wanted, within 10 days
    dict(items=["cushion"], days=4, text="Cushion cover from {no} is too big for my cushions. Please refund.", next="recommend", rec="return_refund", why="size, refund asked, day 4"),
    dict(items=["mat"], days=2, text="The door mat ({no}) does not fit at our door, I'd like to return it.", next="recommend", rec="return_refund", why="size, return, day 2"),
    dict(items=["lamp"], days=6, text="Lamp in {no} is too tall for the side table. I want to return it.", next="recommend", rec="return_refund", why="size, return, day 6"),
    # refuse: outside the 10-day window
    dict(items=["bedsheet"], days=13, text="I want to return order {no}, I changed my mind.", next="recommend", rec="refuse", why="changed mind, day 13 > 10"),
    dict(items=["towel"], days=18, text="Please refund order {no}. We don't need these towels.", next="recommend", rec="refuse", why="not needed, day 18"),
    dict(items=["curtain"], days=12, text="Curtains ({no}) are too long. I want my money back.", next="recommend", rec="refuse", why="size but refund (not exchange), day 12 > 10"),
    dict(items=["cushion"], days=20, text="Return {no} please, ordered by mistake.", next="recommend", rec="refuse", why="mistake, day 20"),
    dict(items=["lamp"], days=11, text="Lamp from {no}, don't like it. Return please.", next="recommend", rec="refuse", why="don't like, day 11"),
    # exchange for size after 10 but within 15 days
    dict(items=["bedsheet"], days=12, text="The bedsheet ({no}) is too small, could you exchange it for a bigger size?", next="recommend", rec="exchange", why="size exchange, day 12 <= 15"),
    dict(items=["curtain"], days=14, text="Order {no} curtains are too short, I'd like another size please.", next="recommend", rec="exchange", why="size exchange, day 14 <= 15"),
    # refuse: item type
    dict(items=["nightwear"], days=2, text="The nightwear set from {no} is too tight, I want to return it.", next="recommend", rec="refuse", why="innerwear, size: not returnable"),
    dict(items=["mono"], days=3, text="I don't like the monogrammed towel ({no}), please refund.", next="recommend", rec="refuse", why="customised, don't like"),
    dict(items=["clear"], days=1, text="Returning the clearance table runner from {no}, changed my mind.", next="recommend", rec="refuse", why="clearance, changed mind"),
    dict(items=["gift"], days=2, text="I want to return the gift card in order {no}, not needed.", next="recommend", rec="refuse", why="gift card, not needed"),
    # our mistake, with a photo
    dict(items=["lamp"], days=2, photo=True, text="The lamp in {no} arrived broken, the base is cracked. Photo attached. Refund please.", next="recommend", rec="return_refund", why="damaged + photo"),
    dict(items=["bedsheet"], days=5, photo=True, text="Bedsheet from {no} has a big stain. Photo attached.", next="recommend", rec="return_refund", why="damaged + photo"),
    dict(items=["curtain"], days=4, photo=True, text="One curtain in {no} is torn at the top. Please send a replacement, photo attached.", next="recommend", rec="exchange", why="damaged + photo + replacement"),
    dict(items=["towel"], days=3, photo=True, text="Towels in {no} are damaged, holes in two of them. Exchange please, see the photo.", next="recommend", rec="exchange", why="damaged + photo + exchange"),
    dict(items=["cushion"], days=6, photo=True, text="Cushion cover ({no}) zip is stuck and won't close. Photo attached, I want an exchange.", next="recommend", rec="exchange", why="defective + photo + exchange"),
    dict(items=["nightwear"], days=4, photo=True, text="The nightwear set in {no} has a torn seam on arrival. Photo attached. Refund please.", next="recommend", rec="return_refund", why="innerwear but damaged: our mistake"),
    dict(items=["mono"], days=5, photo=True, text="The monogrammed towel from {no} has the wrong name stitched, I got the wrong design. Photo attached, please refund.", next="recommend", rec="return_refund", why="customised but wrong: our mistake"),
    dict(items=["mat"], days=2, photo=True, text="You sent the wrong item for {no}, I ordered a coir mat and got a rubber one. Please send the correct one. Photo attached.", next="recommend", rec="exchange", why="wrong item + photo + correct one"),
    dict(items=["bedsheet"], days=8, photo=True, text="Wrong colour received in {no}, I ordered blue and got grey. Photo attached. Send the correct one please.", next="recommend", rec="exchange", why="wrong item + photo"),
    dict(items=["quilt"], days=2, photo=True, text="The quilt in {no} came with a big tear. Photo attached. I want a refund.", next="recommend", rec="return_refund", exception=True, why="damaged + photo; Rs 6499 above the limit"),
    dict(items=["rug"], days=4, photo=True, text="Rug from {no} is damaged, threads coming out. Photo attached. Refund please.", next="recommend", rec="return_refund", exception=True, why="damaged + photo; Rs 7800 above the limit"),
    # missing part: partial refund
    dict(items=["towel"], days=2, text="Order {no}: the towel set had 4 towels, only two came in the box. One is missing.", next="recommend", rec="partial_refund", why="missing part"),
    dict(items=["curtain"], days=3, text="Curtain pair from {no} is incomplete, only one curtain in the package.", next="recommend", rec="partial_refund", why="missing part"),
    dict(items=["lamp"], days=5, text="The lamp shade is missing from order {no}.", next="recommend", rec="partial_refund", why="missing part"),
    # our mistake, no photo: ask for one
    dict(items=["lamp"], days=1, text="Lamp from {no} arrived broken. I want a refund.", next="ask_proof", code="damaged", after_photo="return_refund", why="damaged, no photo"),
    dict(items=["bedsheet"], days=3, text="The bedsheet ({no}) colour bleeds in the first wash. Replace it please.", next="ask_proof", code="defective", after_photo="exchange", why="defective, no photo"),
    dict(items=["cushion"], days=2, text="Wrong item received in order {no}.", next="ask_proof", code="wrong_item", after_photo="return_refund", why="wrong item, no photo"),
    dict(items=["towel"], days=7, text="The towels in {no} are torn. Please do something.", next="ask_proof", code="damaged", after_photo="return_refund", why="damaged, no photo"),
    dict(items=["curtain"], days=5, text="Curtain rod rings broken in {no}, they came damaged.", next="ask_proof", code="damaged", why="damaged, no photo"),
    dict(items=["mat"], days=4, text="Received a different colour mat for order {no}.", next="ask_proof", code="wrong_item", why="wrong item, no photo"),
    # unclear: a person, with the question
    dict(items=["bedsheet"], days=3, extra_orders=[5], text="I want to return the item I received, I don't like it.", next="person", code="which_order", why="two recent orders, no number"),
    dict(items=["towel"], days=2, extra_orders=[6], text="Please take back what you delivered, changed my mind.", next="person", code="which_order", why="two recent orders, no number"),
    dict(items=["cushion"], days=2, text="Return order KH9999 please, don't need it.", next="person", code="which_order", why="the number is not theirs"),
    dict(items=["lamp"], days=3, text="I want to return order {no}.", next="person", code="reason", why="no reason given"),
    dict(items=["curtain"], days=2, text="Hi, need a return for {no}, please call me.", next="person", code="reason", why="no reason given"),
    dict(items=["bedsheet"], days=4, text="Order {no} - return.", next="person", code="reason", why="no reason given"),
    dict(items=["towel"], days=0, status="shipped", text="I don't need order {no} any more, please refund.", next="person", code="not_delivered", why="not delivered yet"),
    dict(items=["lamp"], days=0, status="packed", text="Changed my mind about {no}, return it.", next="person", code="not_delivered", why="not delivered yet"),
    dict(items=["bedsheet"], days=25, text="The bedsheet from {no} is torn, I only opened it now.", next="person", code="late_claim", why="damage reported on day 25 > 15"),
    dict(items=["curtain"], days=30, photo=True, text="Curtains ({no}) stopped working, the motor is dead. Photo attached.", next="person", code="late_claim", why="fault on day 30 > 15"),
    dict(items=["bedsheet", "towel"], days=3, text="I want to return part of order {no}, changed my mind.", next="person", code="which_item", why="two items, none named"),
    dict(items=["cushion", "mat"], days=2, text="One thing in {no} is not needed, please refund it.", next="person", code="which_item", why="two items, none named"),
    dict(items=["lamp", "towel"], days=4, text="Return the lamp from {no}, don't like it.", next="recommend", rec="return_refund", why="two items, the lamp named, day 4"),
    dict(items=["rug"], days=2, text="Order {no}: the rug is not needed any more, please refund.", next="recommend", rec="return_refund", exception=True, why="not needed, day 2; Rs 7800 above the limit"),
    dict(items=["mat"], days=5, text="I don't like the jute rug colour, return please. Order {no}", next="recommend", rec="refuse", order_no=None, why="placeholder replaced below"),
]


def main():
    cases = [dict(c) for c in MAIN]
    # The last case: a second request for an order that already has an open return (case 41, the lamp waiting for a photo).
    j = next(k for k, c in enumerate(cases) if c["text"].startswith("Lamp from {no} arrived broken"))
    cases[-1] = dict(items=["lamp"], days=1, email=f"s{j + 1:02d}@example.com", no_order=True, order_no=f"KH{1000 + j}",
                     text="Did you get my message about the broken lamp in {no}? I want a refund.", next="person", code="already_open",
                     why="a return for this order is already open (the broken lamp case, waiting for a photo)")
    assert len(cases) == 60, len(cases)
    orders, reqs = build(cases, "S", 1000)
    with open(os.path.join(HERE, "scenarios.json"), "w") as f:
        json.dump({"now": iso(NOW), "orders": orders, "requests": reqs}, f, indent=1)
    from collections import Counter
    print("requests", len(reqs), Counter(r["key"]["next"] + ":" + (r["key"]["rec"] or r["key"]["code"]) for r in reqs))
    holdout()


def holdout():
    cases = [
        dict(items=["bedsheet"], days=2, text="hey!! sheet from {no} isn't the right fit for my mattress, can u exchange for a queen one?", next="recommend", rec="exchange", why="size, exchange, day 2"),
        dict(items=["towel"], days=5, text="Not happy with the towels, want to send them back (order {no})", next="ask_proof", code="", why="'not happy' alone: no reason word -> person? key: reason"),
        dict(items=["lamp"], days=3, photo=True, text="lamp {no} reached in pieces, pic attached, pls refund", next="recommend", rec="return_refund", why="damaged (pieces) + photo"),
        dict(items=["curtain"], days=16, text="Curtains from {no} are too long, exchange please", next="recommend", rec="refuse", why="size exchange, day 16 > 15"),
        dict(items=["cushion"], days=9, text="We have no use for the cushion covers now. {no}. Kindly refund.", next="recommend", rec="return_refund", why="no use: changed mind words? key"),
        dict(items=["mono"], days=2, text="Monogram towel ({no}) is too small, can I return?", next="recommend", rec="refuse", why="customised, size"),
        dict(items=["gift"], days=1, text="Please refund the gift card in {no}, bought it by mistake", next="recommend", rec="refuse", why="gift card"),
        dict(items=["quilt"], days=4, photo=True, text="Quilt from {no} has a manufacturing defect - stitching coming apart. photo attached. Refund pls", next="recommend", rec="return_refund", exception=True, why="defect + photo, above limit"),
        dict(items=["rug"], days=2, text="The rug in {no} smells very bad, unusable", next="person", code="reason", why="smell: not in the words -> person"),
        dict(items=["mat"], days=3, text="Mat from {no} came in the wrong size", next="ask_proof", code="wrong_item", why="wrong size: wrong item, no photo"),
        dict(items=["towel"], days=1, text="Only 3 of the 4 towels arrived in {no}", next="recommend", rec="partial_refund", why="missing (only 3 of 4)"),
        dict(items=["bedsheet"], days=7, text="Sheet {no}: I'd like to return it, the fabric feels rough", next="person", code="reason", why="quality complaint not in words"),
        dict(items=["lamp"], days=40, text="Lamp {no} stopped working", next="person", code="late_claim", why="fault day 40"),
        dict(items=["cushion"], days=12, text="Returning cushion covers from {no}, did not like the shade", next="recommend", rec="refuse", why="did not like, day 12"),
        dict(items=["clear"], days=2, photo=True, text="Clearance runner in {no} arrived torn. Photo attached. Refund.", next="recommend", rec="return_refund", why="clearance but damaged"),
        dict(items=["curtain"], days=6, text="I want a refund for {no}, curtains are not as shown on the website", next="person", code="reason", why="not as shown: unclear"),
        dict(items=["bedsheet"], days=3, status="out_for_delivery", text="cancel and refund {no}", next="person", code="not_delivered", why="not delivered"),
        dict(items=["towel", "cushion"], days=2, text="Want to return something from {no}", next="person", code="which_item", why="two items, none named, no reason"),
        dict(items=["lamp"], days=2, photo=True, text="Got a blue lamp instead of white in {no}, photo attached, want the right one", next="recommend", rec="exchange", why="wrong (instead of) + photo + right one"),
        dict(items=["mat"], days=10, text="Door mat {no} is too small, refund please", next="recommend", rec="return_refund", why="size, refund, day 10"),
    ]
    # Case 2's honest key: 'not happy' gives no reason code, so a person asks what is wrong.
    cases[1].update(next="person", code="reason")
    orders, reqs = build(cases, "H", 3000)
    with open(os.path.join(HERE, "holdout.json"), "w") as f:
        json.dump({"now": iso(NOW), "orders": orders, "requests": reqs}, f, indent=1)
    print("holdout", len(reqs))


if __name__ == "__main__":
    main()
