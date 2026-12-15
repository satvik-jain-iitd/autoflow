#!/usr/bin/env python3
"""
generate.py - MKT-3 demo: the brand sheet of a home store and 60 drafts with planted issues, plus the answer key (which
issue kinds each draft has). Written before any MKT-3 run. Also writes holdout.json: 24 drafts, 8 of them with tone or claim words the main set never uses,
kept unseen until the last run.

Planted: rule issues (banned words, a missing required line, a misspelt name, too long, too many links or hashtags,
an image without alt text), tone and claim issues in the sheet's words, shouting, exclamation marks, and tone or claim
issues in words the sheet does not list (only the model can catch those). 15 drafts are clean.
"""
import json
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
RULES = [("banned", "all", "cheap", "good value"), ("banned", "all", "click here", "see the range"), ("banned", "all", "dirt cheap", "good value"),
         ("required", "instagram", "#KaveriHome", ""), ("required", "email", "You get this email because you shop with us.", ""),
         ("claim", "all", "guaranteed", "say what the guarantee covers, or remove it"), ("claim", "all", "best in Pune", "loved in Pune"),
         ("claim", "all", "lowest price", "fair price"), ("claim", "all", "100% pure", "pure cotton"), ("claim", "all", "cures", "remove the health promise"),
         ("tone", "all", "insane", "remove"), ("tone", "all", "crazy deal", "good offer"), ("tone", "all", "OMG", "remove"), ("tone", "all", "hurry up", "the offer ends on <date>"),
         ("name", "all", "Kavery=>Kaveri", ""), ("name", "all", "Kaveri home=>Kaveri Home", ""),
         ("max_length", "instagram", "600", ""), ("max_length", "linkedin", "1300", ""), ("max_length", "gbp", "750", ""),
         ("max_links", "instagram", "0", ""), ("max_links", "linkedin", "1", ""), ("max_links", "gbp", "1", ""),
         ("max_hashtags", "instagram", "8", ""), ("max_hashtags", "linkedin", "3", ""), ("alt_text", "instagram", "", ""), ("alt_text", "linkedin", "", "")]
BASES = {
    "instagram": "New cotton bedsheets are in at Kaveri Home Store. Soft, breathable and made to last. Visit us on FC Road this week. #KaveriHome #Bedsheets",
    "linkedin": "This month we moved our bedsheet range to cotton from two family mills in Solapur. Here is what changed for our customers and why we did it.",
    "gbp": "Fresh stock of cotton bedsheets and towels at Kaveri Home Store, FC Road. Open 10 am to 9 pm, all days.",
    "email": "Hi, our new cotton range is here. Come and see it at FC Road this week.\nYou get this email because you shop with us.",
}
PLANTS = {
    "banned": [("cheap", " These are cheap and good."), ("click here", " Click here for more."), ("dirt cheap", " Dirt cheap prices this week.")],
    "required line": [("", None)],
    "name spelling": [("Kavery", " Thanks for shopping at Kavery."), ("Kaveri home", " See you at Kaveri home soon.")],
    "length": [("", " " + "Our towels are woven in Solapur and washed twice before they reach you. " * 14)],
    "links": [("https://kaveri.example.com/sale", " Shop: https://kaveri.example.com/sale and https://kaveri.example.com/new")],
    "hashtags": [("#Home", " #Home #Decor #Cotton #Pune #Sale #Bedroom #Style #Living #Gift")],
    "alt text": [("", None)],
    "claim": [("guaranteed", " Comfort guaranteed."), ("best in Pune", " The best in Pune, ask anyone."), ("lowest price", " Lowest price on FC Road."), ("cures", " Our pillow cures neck pain.")],
    "tone": [("insane", " These prices are insane."), ("crazy deal", " A crazy deal for you."), ("OMG", " OMG, look at these colours."), ("hurry up", " Hurry up before it ends.")],
    "shout": [("", " HUGE SALE TODAY ONLY.")], "bangs": [("", " Come today!!!")],
}
UNLISTED = [("claim", "never find a cheaper price", " You will never find a cheaper price anywhere."), ("claim", "fix your back pain", " This mattress will fix your back pain."),
            ("tone", "slaps", " Dude, this sale slaps."), ("tone", "loser", " Don't be a loser, buy today.")]


def make(rnd, n_rule, n_tone, n_unlisted, n_clean, prefix, unlisted=UNLISTED):
    drafts = []
    kinds_rule = ["banned", "required line", "name spelling", "length", "links", "hashtags", "alt text"]
    i = 0

    def add(channel, text, kinds, quotes, has_image=False, alt="A folded white bedsheet on a bed"):
        nonlocal i
        i += 1
        drafts.append({"id": f"{prefix}{i:02d}", "channel": channel, "text": text, "has_image": has_image, "alt_text": alt, "key": {"kinds": sorted(set(kinds)), "quotes": quotes}})
    for j in range(n_rule):
        k = kinds_rule[j % len(kinds_rule)]
        ch = {"required line": rnd.choice(["instagram", "email"]), "length": rnd.choice(["instagram", "gbp"]), "links": rnd.choice(["instagram", "linkedin"]),
              "hashtags": "instagram", "alt text": rnd.choice(["instagram", "linkedin"])}.get(k, rnd.choice(list(BASES)))
        text = BASES[ch]
        quote, extra = rnd.choice(PLANTS[k])
        if k == "required line":
            text = text.replace("#KaveriHome ", "").replace("\nYou get this email because you shop with us.", "")
        elif k == "links" and ch == "instagram":
            extra = " Shop: https://kaveri.example.com/sale"
        if extra:
            text += extra
        add(ch, text, [k], [quote] if quote else [], has_image=(k == "alt text") or rnd.random() < 0.3, alt="" if k == "alt text" else "A folded white bedsheet on a bed")
    for j in range(n_tone):
        k = ["claim", "tone", "shout", "bangs"][j % 4]
        ch = rnd.choice(["linkedin", "gbp", "email"])
        quote, extra = rnd.choice(PLANTS[k])
        add(ch, BASES[ch] + extra, ["tone" if k in ("shout", "bangs") else k], [quote] if quote else [])
    for j in range(n_unlisted):
        k, quote, extra = unlisted[j % len(unlisted)]
        ch = rnd.choice(["linkedin", "gbp", "email"])
        add(ch, BASES[ch] + extra, [k], [quote])
    for j in range(n_clean):
        ch = rnd.choice(list(BASES))
        add(ch, BASES[ch], [], [], has_image=rnd.random() < 0.4)
    rnd.shuffle(drafts)
    return drafts


def main():
    rows = [{"record_key": f"R{i + 1:02d}", "kind": k, "channel": c, "value": v, "fix": f} for i, (k, c, v, f) in enumerate(RULES)]
    d = make(random.Random(3303), 25, 16, 4, 15, "D")
    json.dump({"rules": rows, "drafts": d}, open(os.path.join(HERE, "scenarios.json"), "w"), indent=1)
    other = [("claim", "doctor recommended", " Doctor recommended for better sleep."), ("tone", "grab it fast", " Grab it fast, guys."),
             ("claim", "zero risk", " Zero risk, full comfort."), ("tone", "mind-blowing", " Mind-blowing colours this season.")]
    h = make(random.Random(6606), 8, 4, 8, 4, "H", other)
    json.dump({"rules": rows, "drafts": h}, open(os.path.join(HERE, "holdout.json"), "w"), indent=1)
    print("main", len(d), "holdout", len(h))


if __name__ == "__main__":
    main()
