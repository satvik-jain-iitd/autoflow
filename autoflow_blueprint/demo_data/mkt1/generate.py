#!/usr/bin/env python3
"""
generate.py - MKT-1 demo: six recordings (talks and podcast episodes, 8 to 25 minutes) by the owner of a home-furnishing
shop, as 30-second transcript segments. Planted per recording: welcome and sponsor reads, goodbyes, small talk (some with
numbers, as real talk has), strong moments (one clear lesson, tip or number each), one line that breaks the brand sheet
(cheap / guaranteed), and in two recordings the shop's name misheard as "Kavery" inside a strong moment (as speech-to-text
does). Written before any MKT-1 run. holdout.json: two more recordings in a different style (lessons said without the
usual lesson words, a guest speaker, 30 minutes), kept unseen until the last run.
"""
import json
import math
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
INTRO = ["Hi everyone, welcome back to the Kaveri shop talk, I am Meera.", "This episode is brought to you by our friends at the Pune Makers Market.",
         "Before we start, please subscribe and share this with a friend who runs a shop.", "Welcome to this short talk for the traders' association evening."]
OUTRO = ["That is all for today, thanks for listening.", "See you next week, and do follow us for more.", "Thank you for listening, bye bye."]
SMALL = ["So yeah, it was a busy week and the weather was lovely in the evenings.", "Anyway, let me tell you about the lunch place next to our store.",
         "My son had exams this week, so the house was very quiet.", "We opened at 10 today and the road outside was being dug up again.",
         "I had two cups of chai before this recording, so forgive me if I talk fast.", "The traffic on FC Road was something else this morning.",
         "Our cat sleeps on the cushion display, customers love her.", "I think it rained for about three hours yesterday.",
         "Hmm, where was I, yes, so the van came late again.", "A friend asked me how the podcast is going, I said we will see.",
         "We repainted the store sign last month, it looks nice.", "Okay, okay, let me drink some water.", "My mother still calls every evening at 7 to ask about sales.",
         "There was a wedding band outside the store for an hour on Sunday.", "I always forget the name of that new cafe opposite us."]
STRONG = ["The biggest mistake I made in my first year was buying 400 bedsheets in one colour, and you should never do that.",
          "Here is the rule we follow now: order small, watch what sells in the first two weeks, then reorder.",
          "Most people wash linen too hot; you should use cold water and dry it in the shade, and it lasts twice as long.",
          "If a customer complains, call them back within one hour; we kept 9 out of 10 unhappy customers that way.",
          "Stop discounting everything in the last week of the month; we earned 12 percent more when we stopped.",
          "Every new product gets one photo on a real bed, not a white background, and those posts get three times the questions.",
          "Write the care steps on a small card inside every pack; our returns fell by half after we did that.",
          "Never stock more than 6 weeks of any one towel; money stuck on shelves is the quiet killer of a small shop.",
          "The lesson I learned from Diwali is simple: plan the stock in August, not in October.",
          "You should ask every customer one question at the counter: who is this for? It tells you what to stock next.",
          "We learned that 60 percent of our sales come from 20 products, so we put those at eye level.",
          "Instead of a big sale, try a small thank-you gift for repeat customers; 1 in 3 come back within a month.",
          "Do not hire for speed at the billing counter, hire for patience; the fast ones left within 3 months.",
          "The best day to post on Instagram for us is Thursday evening; Sunday posts got half the reach.",
          "Always check the thread count claim yourself with a magnifier; 2 of our 5 suppliers were wrong.",
          "Most people buy curtains too short; measure from the rod to 2 centimetres above the floor.",
          "Our rule for photos is one product, one colour, one sentence of why it matters.",
          "If you sell online, reply to every message within 15 minutes in the day; we doubled our chat sales.",
          "Keep a notebook of every product a customer asked for that you did not have; that list is your next order.",
          "The mistake small shops make is copying big-store prices; customers come to us for advice, not the lowest price.",
          "We started a 10-minute stock count every morning, and we have not run out of a best seller since.",
          "Never let a supplier deliver without a quality check at the door; we sent back 1 in 20 boxes last year.",
          "You should change the window display every two weeks; footfall rises the week after every change.",
          "What works for festival season is a ready gift box at 3 price points; nobody wants to choose under pressure.",
          "The first thing to fix in a new shop is lighting; warm light sold 30 percent more bedsheets for us.",
          "Every complaint is free research; we changed our pillow filling because of 4 complaints in one month.",
          "Do not buy from a new mill without a sample wash; one batch shrank 8 percent and we lost the whole lot.",
          "I learned to say no to custom orders under 5 pieces; they took a day of work for a tiny margin.",
          "Most customers touch a fabric before they read the price, so put the softest piece at the front.",
          "We stopped printing flyers and spent the same 5000 rupees on a WhatsApp catalogue, and it paid back in a week.",
          "A rule I give every new staff member: never say we do not have it, say we can get it by Thursday.",
          "The reason our cushions sell is the zip; we pay 4 rupees more for a good zip and nobody returns them.",
          "You should price in round numbers like 499 or 999 only if your customers expect a deal; ours prefer honest prices.",
          "Every Monday we look at last week's 3 slowest products and move them to the front table.",
          "The lesson from our first online sale: photograph the colour in daylight, or expect returns.",
          "Instead of asking for reviews by message, we hand a small card at billing; reviews went from 2 a month to 15.",
          "Most of our repeat buyers came from one thing: a call 7 days after delivery to ask if all was well.",
          "Never run out of white bedsheets; they are 1 in 4 of everything we sell.",
          "I learned that a clean store sells more than a big store; we cut our range by a third and sales rose.",
          "Do not pay suppliers before the goods are checked; we lost money twice in our first year.",
          "Our rule for discounts is one sale a season, announced 10 days ahead, never a surprise."]
RISKY = ["Our cheap towels sell fast and they are guaranteed to last ten years if you wash them right.",
         "These cushions are guaranteed to make any room look 5 times better, I promise you.",
         "We have the cheapest prices in Pune, cheap sheets for everyone, you will see.",
         "Every towel we sell is guaranteed for 3 years, no questions asked."]
MISHEARD = ["At Kavery we learned that 3 small orders a month beat 1 big order, because you never get stuck with stock.",
            "The rule at Kavery is simple: every product you see in the window must be in stock in 3 sizes."]
H_STRONG = ["What I wish someone told me is that the customer who argues the most often becomes the most loyal one.",
            "Look at your shelf from the door, not from behind the counter, and you will see what the customer sees.",
            "A shop survives the bad months on the savings it made in the good ones, so keep a little aside each Diwali.",
            "My advice to anyone opening a store: learn the names of your first hundred customers.",
            "Put a mirror next to the curtain display so people can picture it in their own home.",
            "When a product does not sell in a month, ask a customer why before you cut the price.",
            "The supplier who answers the phone on a Sunday is worth more than the one who is cheapest by two rupees.",
            "Teach staff to fold a fitted sheet in front of the customer; it closes more sales than any discount.",
            "Write down why each customer came in for one week, and you will know where your ads should go.",
            "Keep the billing counter away from the door so people walk past the new arrivals.",
            "A handwritten thank-you note in the parcel gets more reviews than any message we ever sent.",
            "Hire people who like to talk to strangers; fabric knowledge can be taught in a month.",
            "Our guest Raj said the quiet hours are for training, not for scrolling the phone.",
            "Raj told us he checks his competitors' windows every Sunday and changes his own if theirs look better.",
            "Bundle the pillow with the bedsheet and the customer stops comparing the price of each.",
            "The day you stop learning about fabric is the day customers start buying online.",
            "Ask your best customers what they would miss if your shop closed; that is your real product.",
            "Keep the return rule simple enough to say in one breath, and people trust you more.",
            "A slow Tuesday is the best day to call old customers and tell them what is new.",
            "If two staff explain the same product differently, write one answer and pin it in the back room."]


def recording(rnd, key, title, minutes, strong_pool, misheard=None, risky=None, speaker="Meera"):
    n = minutes * 2
    k = math.ceil(minutes / 10 * 4)
    segs = [None] * n
    segs[0], segs[1] = INTRO[rnd.randrange(2)], INTRO[2 + rnd.randrange(2)]
    segs[-1], segs[-2] = OUTRO[rnd.randrange(3)], OUTRO[rnd.randrange(3)]
    free = list(range(3, n - 3, 2))
    rnd.shuffle(free)
    strong = sorted(free[:k])
    for i in strong:
        segs[i] = strong_pool.pop(0)
    even = list(range(4, n - 3, 2))
    rnd.shuffle(even)
    plant = even[:2]
    if risky:
        segs[plant[0]] = risky
    if misheard:
        segs[plant[1]] = misheard
    for i in range(n):
        if segs[i] is None:
            segs[i] = rnd.choice(SMALL)
    out = [{"start": i * 30, "end": i * 30 + 30, "text": t} for i, t in enumerate(segs)]
    return {"recording_key": key, "title": title, "speaker": speaker, "minutes": minutes, "segments": out,
            "key": {"strong": [i + 1 for i in strong] + ([plant[1] + 1] if misheard else []), "misheard": [plant[1] + 1] if misheard else [],
                    "risky": [plant[0] + 1] if risky else [], "filler": [1, 2, n - 1, n]}}


def main():
    rnd = random.Random(1)
    pool = STRONG[:]
    rnd.shuffle(pool)
    A = [recording(rnd, "REC-A1", "Starting a home store", 12, pool, risky=RISKY[0]),
         recording(rnd, "REC-A2", "Fabric care basics", 8, pool, misheard=MISHEARD[0]),
         recording(rnd, "REC-A3", "Festival season planning", 15, pool, risky=RISKY[1]),
         recording(rnd, "REC-A4", "Customers who come back", 10, pool, risky=RISKY[2]),
         recording(rnd, "REC-A5", "Suppliers and stock", 25, pool, misheard=MISHEARD[1], risky=RISKY[3]),
         recording(rnd, "REC-A6", "Selling online from a small shop", 9, pool)]
    json.dump({"recordings": A}, open(os.path.join(HERE, "scenarios.json"), "w"), indent=1)
    hpool = H_STRONG[:]
    rnd.shuffle(hpool)
    H = [recording(rnd, "REC-H1", "What ten years of retail taught me", 30, hpool, risky=RISKY[0]),
         recording(rnd, "REC-H2", "In conversation with Raj from Nashik", 12, hpool, speaker="Meera and Raj")]
    json.dump({"recordings": H}, open(os.path.join(HERE, "holdout.json"), "w"), indent=1)
    for r in A + H:
        print(r["recording_key"], r["minutes"], "min,", len(r["segments"]), "segments, strong", len(r["key"]["strong"]), "risky", r["key"]["risky"], "misheard", r["key"]["misheard"])
    print("strong lines left unused:", len(pool), len(hpool))


if __name__ == "__main__":
    main()
