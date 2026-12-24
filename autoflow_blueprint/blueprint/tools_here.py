"""
tools_here.py - what each known tool does in each entry workflow (MAIN). One line per tool, in the order of the table
BEFORE YOU START. The table itself (links, other choices, docs) is made by tools.need(); the build stops when a workflow
uses a tool that is not named here, or when a tool named here is not used.

A line reads on from the word "It": simple words, true to the code. Kept apart from the system files on purpose: a change in
a system file does not touch this one.

(tool, line) or (tool, line, {"must": ..., "other": [...], "kind": "own tool"}):
  must   another text for the column "Must have?"
  other  the choices for this workflow, when they differ from the ones in tools.NEED
  kind   "own tool" = a tool of the client that sends its news to the workflow's web link (a webhook with a secret key)
         "own file" = a file the client brings
"""
YES = "asks for a yes before each email goes out."
OWN, FILE = {"kind": "own tool"}, {"kind": "own file"}
NO_DRIVE = {"other": []}  # the next step reads the file from the folder again, and it cannot read it from Google Drive

ROWS = {
    # ---- the error alert
    "CORE_MAIN_01": [("Telegram", "tells the team at once when a workflow stops.")],

    # ---- Sales
    "SAL1_MAIN_01": [("Groq AI", "reads each message and writes the reply."), ("Gmail", "sends the reply by email."),
                     ("Telegram", "asks the team for a yes, and tells them the news."), ("n8n tables", "keeps the leads and the messages.")],
    "SAL1_MAIN_02": [("Groq AI", "reads each message and writes the reply."), ("Gmail", "brings each new email in, and sends the reply."),
                     ("Telegram", "asks the team for a yes, and tells them the news."), ("n8n tables", "keeps the leads and the messages.")],
    "SAL1_MAIN_03": [("Telegram", "shows the numbers to the team each morning."), ("n8n tables", "keeps the leads and the messages.")],
    "SAL1_MAIN_04": [("WhatsApp", "brings each message in, and takes the reply back."), ("Groq AI", "reads each message and writes the reply."),
                     ("Telegram", "asks the team for a yes, and tells them the news."), ("n8n tables", "keeps the leads and the messages.")],
    "SAL1_MAIN_05": [("Your other tool", "sends each new message to this workflow.", OWN), ("Groq AI", "reads each message and writes the reply."),
                     ("Gmail", "sends the reply by email."),
                     ("Telegram", "asks the team for a yes, and tells them the news."), ("n8n tables", "keeps the leads and the messages.")],
    "SAL2_MAIN_01": [("Gmail", "sends the free times to the lead."), ("Telegram", YES), ("Bookings list", "knows your free times and the booked visits."),
                     ("n8n tables", "keeps the times that we offered.")],
    "SAL2_MAIN_02": [("Gmail", "tells the lead that the time is booked."), ("Telegram", "asks for a yes, and tells the team about each booking."),
                     ("Bookings list", "knows your free times and the booked visits."), ("n8n tables", "keeps the times that we offered.")],
    "SAL3_MAIN_01": [("Gmail", "sends a friendly reminder to each lead."), ("Telegram", "asks for a yes, and tells the owner when a lead is closed."),
                     ("n8n tables", "keeps the leads and each reminder.")],
    "SAL4_MAIN_01": [("Gmail", "sends the quote with a private link."), ("Telegram", "asks for a yes before each quote goes out."),
                     ("UPI", "adds a link to pay a part first."), ("Folder for files", "keeps each quote as a file.", NO_DRIVE),
                     ("Gotenberg", "turns the quote into a PDF file."), ("n8n tables", "keeps the price list and the quotes.")],
    "SAL4_MAIN_02": [("Gmail", "sends the welcome letter to the customer."), ("Telegram", "tells the owner, and asks for a yes on the letter."),
                     ("n8n tables", "keeps the quotes, the bills and the customers.")],
    "SAL4_MAIN_03": [("n8n tables", "keeps each quote, so we can show it.")],
    "SAL5_MAIN_01": [("Your company list", "names the companies, one on each line.", dict(FILE, account="Save it from Excel or Google Sheets", know=["It must be a CSV file. Excel and Google Sheets can save one."])), ("n8n tables", "keeps the companies, and who said stop.")],
    "SAL5_MAIN_02": [("Gmail", "sends each note to the company."), ("Telegram", "asks for a yes before each note goes out."),
                     ("n8n tables", "keeps the companies, and who said stop.")],
    "SAL5_MAIN_03": [("n8n tables", "keeps the list of people who said stop.")],

    # ---- Support
    "SUP1_MAIN_01": [("Your help desk tool", "sends each question to this workflow.", dict(OWN, other=[("Our support inbox", None)])),
                     ("Gmail", "sends the answer to the customer."), ("Telegram", "asks for a yes, and tells the owner when we find no answer."),
                     ("n8n tables", "keeps the orders, the visits and the projects.")],
    "SUP2_MAIN_01": [("Groq AI", "finds the topic when our simple rules cannot."), ("Gmail", "thanks the customer by email."),
                     ("Telegram", "asks for a yes, and tells the owner about urgent messages."), ("n8n tables", "keeps the customers and their questions.")],
    "SUP2_MAIN_02": [("Telegram", "warns the team before an answer is late."), ("n8n tables", "keeps the questions and the time to answer by.")],
    "SUP2_MAIN_03": [("Telegram", "tells the team when a number is not in the list."), ("n8n tables", "keeps the questions and the time of each answer.")],
    "SUP3_MAIN_01": [("Gmail", "reminds each person of the visit."), ("Telegram", YES), ("n8n tables", "keeps the visits and each reminder.")],
    "SUP3_MAIN_02": [("Gmail", "sends new times when someone cannot come."), ("Telegram", "asks for a yes, and tells the team when a visit is off."),
                     ("Bookings list", "knows your free times and the booked visits."), ("n8n tables", "keeps the visits and each answer.")],
    "SUP3_MAIN_03": [("Telegram", "tells the team when a number is not in the list."), ("n8n tables", "keeps the visits, and who came.")],
    "SUP4_MAIN_01": [("Gmail", "sends our answer to the customer."), ("Telegram", "asks a person to decide each case."),
                     ("n8n tables", "keeps the orders and the returns.")],
    "SUP4_MAIN_02": [("Folder for files", "keeps the photos that customers send."), ("Gmail", "sends our answer to the customer."),
                     ("Telegram", "asks a person to decide each case."), ("n8n tables", "keeps the orders and the returns.")],
    "SUP5_MAIN_01": [("Gmail", "asks each customer how it went."), ("Telegram", YES), ("n8n tables", "keeps the customers and their answers.")],
    "SUP5_MAIN_02": [("Telegram", "tells the owner about each low score."), ("n8n tables", "keeps the scores and what people said.")],
    "SUP5_MAIN_03": [("Your review tool", "sends each new review to this workflow.", OWN), ("Google Business Profile", "puts your answer under the review.", {"must": "If you want it online"}),
                     ("Telegram", "asks the owner for a yes on each answer."), ("n8n tables", "keeps the reviews and our answers.")],

    # ---- Finance
    "FIN1_MAIN_01": [("Gmail", "sends each reminder to the customer."), ("Telegram", "asks for a yes, and tells the owner who to call."),
                     ("UPI", "adds a link to pay to each reminder."), ("n8n tables", "keeps the bills and each reminder.")],
    "FIN1_MAIN_02": [("Your mail tool", "sends each customer answer to this workflow.", OWN), ("Telegram", "tells the owner what the customer wrote."),
                     ("n8n tables", "keeps the bills and each new date.")],
    "FIN2_MAIN_01": [("Groq AI", "reads a bill when our simple rules cannot."), ("Telegram", "asks for a yes on big bills, and tells the team about problems."),
                     ("Folder for files", "keeps the bills that people upload.", NO_DRIVE), ("n8n tables", "keeps the bills and the suppliers.")],
    "FIN2_MAIN_02": [("Gmail", "brings in the bills that come by email."), ("Groq AI", "reads a bill when our simple rules cannot."),
                     ("Telegram", "asks for a yes on big bills, and tells the team about problems."),
                     ("Folder for files", "keeps the bills that come in.", NO_DRIVE), ("n8n tables", "keeps the bills and the suppliers.")],
    "FIN2_MAIN_03": [("Telegram", "tells the owner when the file is ready."), ("Folder for files", "keeps the file for your books.", NO_DRIVE),
                     ("n8n tables", "keeps the list of bills.")],
    "FIN3_MAIN_01": [("Gmail", "asks each client for the papers."), ("Telegram", YES), ("n8n tables", "keeps the clients and the papers we wait for.")],
    "FIN3_MAIN_02": [("Gmail", "tells the client what came and what is missing."), ("Telegram", "asks for a yes, and tells the team about unclear files."),
                     ("Folder for files", "keeps the papers that clients upload.", NO_DRIVE), ("n8n tables", "keeps the clients and the papers we wait for.")],
    "FIN3_MAIN_03": [("Gmail", "reminds clients about the missing papers."), ("Telegram", "asks for a yes, and tells the accountant who is late."),
                     ("n8n tables", "keeps the clients and the papers we wait for.")],
    "FIN4_MAIN_01": [("Your bank statement", "lists each payment that came in.", dict(FILE, account="Get it as a CSV or Excel file")), ("Telegram", "tells the team which payments need a look."),
                     ("n8n tables", "keeps the bills and the payments.")],
    "FIN4_MAIN_02": [("n8n tables", "keeps the bills and the payments.")],
    "FIN4_MAIN_03": [("Razorpay", "sends a message for each payment.", OWN), ("Telegram", "tells the team which payments need a look."),
                     ("n8n tables", "keeps the bills and the payments.")],
    "FIN5_MAIN_01": [("Telegram", "sends the owner the list of dates."), ("n8n tables", "keeps the dates and what is done.")],
    "FIN5_MAIN_02": [("Telegram", "reminds the owner of dates that are close."), ("n8n tables", "keeps the dates and what is done.")],
    "FIN5_MAIN_03": [("Telegram", "tells the team when a date is not in the list."), ("n8n tables", "keeps the dates and what is done.")],

    # ---- Operations
    "OPS1_MAIN_01": [("Telegram", "tells the team when the two lists do not agree."), ("n8n tables", "holds both customer lists.")],
    "OPS1_MAIN_02": [("Your customer list tool", "tells this workflow when a customer changes.", dict(OWN, other=[("Our run each night", None)])),
                     ("Telegram", "tells the team when the two lists do not agree."), ("n8n tables", "holds both customer lists.")],
    "OPS2_MAIN_01": [("Gmail", "sends the welcome letter to the customer."), ("Telegram", YES), ("n8n tables", "keeps a file for each customer.")],
    "OPS2_MAIN_02": [("Folder for files", "keeps the files that customers send."), ("Gmail", "sends free times for the first call."),
                     ("Telegram", "asks for a yes, and tells the owner when work can start."), ("Bookings list", "knows your free times and the booked visits."),
                     ("n8n tables", "keeps the answers and the project.")],
    "OPS2_MAIN_03": [("Gmail", "sends free times for the first call."), ("Telegram", "asks for a yes, and tells the owner when work can start."),
                     ("Bookings list", "knows your free times and the booked visits."), ("n8n tables", "keeps the answers and the project.")],
    "OPS2_MAIN_04": [("Gmail", "reminds customers about things we still need."), ("Telegram", "asks for a yes, and tells the owner who is late."),
                     ("n8n tables", "keeps a file for each customer.")],
    "OPS3_MAIN_01": [("Your web shop", "sends each new order to this workflow.", dict(OWN, must="If you sell online", other=[("Our order form", None)])),
                     ("Telegram", "asks for a yes before we buy more, and tells the team about held orders."),
                     ("Folder for files", "keeps each order to a supplier.", NO_DRIVE), ("Gotenberg", "turns the order to a supplier into a PDF file."),
                     ("n8n tables", "keeps the orders and what is on the shelf.")],
    "OPS3_MAIN_02": [("n8n tables", "keeps the orders and what is on the shelf.")],
    "OPS3_MAIN_03": [("n8n tables", "keeps the orders and what is on the shelf.")],
    "OPS4_MAIN_01": [("Gmail", "sends the plan to workers and customers."), ("WhatsApp", "writes to people who gave no email.", {"must": "If you need it"}),
                     ("Telegram", "asks the planner for a yes on the plan."), ("n8n tables", "keeps the jobs and the workers.")],
    "OPS4_MAIN_02": [("Telegram", "tells the planner when a job was not done."), ("n8n tables", "keeps the jobs and the workers.")],
    "OPS5_MAIN_01": [("Groq AI", "reads the CV and finds proof for each skill."), ("Gmail", "thanks each person by email."), ("Telegram", YES),
                     ("n8n tables", "keeps the people and their points.")],
    "OPS5_MAIN_02": [("Telegram", "sends the boss the list of people."), ("n8n tables", "keeps the people and their points.")],
    "OPS5_MAIN_03": [("Gmail", "sends each person a kind answer."), ("Telegram", YES), ("n8n tables", "keeps the people and their points.")],
    "OPS5_MAIN_04": [("Telegram", "asks for a yes before old data goes."), ("n8n tables", "keeps the people and the last day for their data.")],

    # ---- Marketing
    "MKT1_MAIN_01": [("Whisper", "turns the talk into written words."), ("Groq AI", "picks the best parts of the talk."),
                     ("Telegram", "asks the owner for a yes on each post."), ("n8n tables", "keeps the posts and your brand rules.")],
    "MKT2_MAIN_01": [("LinkedIn page", "shows your posts to people at work."), ("Facebook page", "shows your posts to people who follow you."),
                     ("Google Business Profile", "shows your news next to your shop on Google.", {"must": "Pick one place", "other": [("One of the other two", None)]}),
                     ("Telegram", "tells the owner when a post fails or waits."), ("n8n tables", "keeps the posts that have a yes.")],
    "MKT3_MAIN_01": [("Groq AI", "looks at the tone and the promises in the draft."), ("n8n tables", "keeps your brand rules and each check.")],
    "MKT4_MAIN_01": [("Gmail", "sends the draft to the owner, and to nobody else."), ("n8n tables", "keeps the posts, the news and the questions.")],
    "MKT4_MAIN_02": [("n8n tables", "keeps the news for the next newsletter.")],
    "MKT5_MAIN_01": [("Groq AI", "writes three short lines about the numbers."), ("Gmail", "sends the report to the owner."),
                     ("Telegram", "shows the same report in the chat."), ("n8n tables", "keeps the post numbers, which a person fills in.")],
}

# A tool that the code can reach, but that this workflow does not use as it is set up here. Each one with its reason.
NOT_USED = {
    ("SAL1_MAIN_01", "WhatsApp"): "a form enquiry is answered by email",
    ("SAL1_MAIN_02", "WhatsApp"): "an email enquiry is answered by email",
    ("SAL1_MAIN_05", "WhatsApp"): "an enquiry from another tool is answered by email",
    ("SAL1_MAIN_04", "Gmail"): "a WhatsApp enquiry is answered on WhatsApp",
    ("MKT4_MAIN_01", "Groq AI"): "settings.brand.use_model is off in this workflow's Config",
}
