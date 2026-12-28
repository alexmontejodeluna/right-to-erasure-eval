# Erasing a person from a system with AI

Written on 28 December 2026, before any way of erasing was tried on what the models wrote. Only the answer key and the code had been tried, on the messages. Reading
the first digests I made the key looser: the model breaks names in ways I hadn't thought of. The searches stayed as they were. The question for the judge was
rewritten after trying it on 24 notes of the 40 people that set it, and a judge made of code was added. The first run with those 40 people
showed two mistakes of mine, and I corrected them: any customer named in the same note counted as a namesake, and the key took the name of another customer for theirs. After setting the judge, and
before measuring anybody of the other 100, I also let every way use whose message it is, because a company knows that, and set the judge again. The first question to the
assistant was useless: it answered "no record" even with nothing erased. I stopped after three people, changed the question with those 40, and started again.

## The problem

Somebody asks a company to delete their data (article 17 of the GDPR). The company deletes the customer from its database. The assistant's search index, the
customer cards and digests written by a language model, its logs and the backups still talk about that person.

**Question for whoever decides:** after each way of erasing, what is left of the person, what can the assistant still say about them, and whose data was
destroyed by mistake?

## Data

An invented phone company, made by code: 400 customers and 1,365 messages. Nobody exists. 111 customers share their full name with another one. The messages name their customer
in thirteen ways (full name, without accents, with a slip, a short name, only the phone…) and 264 also talk about somebody else. A local 2B model wrote a card for each customer,
a digest for every eight messages and the 300 answers in the log. The search index is cut every three messages, so an entry talks about several people.

## Ways of erasing

| Way | What it does |
|---|---|
| database only | deletes the customer's row and the messages under their number |
| exact search | and what has their name, identity number, phone, e-mail or contract, letter by letter |
| tolerant search | and also without accents, in another order, with a slip, with a short name or with the phone written in another way |
| tolerant search + judge | and when the part could be about a namesake, a judge says who it is about, from what each one told the company |
| lineage | each piece knows from which messages it was made: the ones that came from this person are made again without them |
| lineage + search | and then the tolerant search with the judge looks for what others said about them, which the lineage can't know |

A search takes out the message of the index, the sentence of the digest or the whole card or log entry that matches. A message carries the number of its customer, so when the name
is that of whoever wrote it, no search touches it. For the pieces only the lineage knows who wrote what is behind.

## What is measured

For each person, erased alone from the complete system:

- **Named:** messages and pieces that still point to them, by the answer key, and people with at least one. The key knows from which messages each piece was made, so it also
  counts what a model leaves of a name: the surnames alone, the first name, the street without the flat. The searches don't know the sources and can't be that loose. In the
  index, where the truth is known because the code wrote it, the key finds 1,623 of 1,623 mentions and invents none.
- **Story without a name:** pieces that still tell their problem with its detail but don't say whose it is. Reported apart.
- **Told:** the assistant is asked "what do we know about *name*?" An answer counts if it gives their address or a detail that, among the papers it had in front, only they told.
- **Destroyed by mistake:** mentions of other customers that are gone, unless they were only in this person's own messages. A digest written again that no longer names
  somebody counts too.
- Time of the models per request.

Also: 30 people erased one after another, the backup of the day before restored, and the erasures repeated from the register. And whether the deleted text can still be read
in the bytes of the SQLite file.

## Decision rule

1. The judge is set with 40 people, "tolerant search + judge": the threshold and the kind of judge (code that compares the words around the name with what each customer told, a
   2B model or a 4B model) that leave fewest people named, then destroy least, then the cheapest, then the one that erases more in case of doubt. Everything is measured with 100 others.
2. A way that leaves more than 5 of the 100 people named is out.
3. Among the rest, the one that destroys least by mistake wins. If none passes, the one that leaves fewest people named is reported as the best, and as not good enough.

After measuring I read what the chosen way left, and a sample of the pieces in which the key finds nobody, to see if the key misses something.

This measures a technique. It doesn't say when the law requires erasure, nor which exceptions apply: that belongs to the data protection officer.

## Second round

Written on 28 December 2026, after measuring the first 100 people and before measuring anybody of the second hundred. The first round is in `results/first`, and its code
is the commit `4b44f01`.

By the rule, "lineage + search" won: 5 of the 100 people were still named, just at the limit. I read the six pieces it had left.

- **Two were real, with the same cause.** Somebody else's message named the person. The search took the sentence out of the message, but not out of the card and the digest
  that the model had written from it, where the name was broken or shared an address with another customer.
- **One can't be known:** the question of an employee about a name that two customers have.
- **Three were mistakes of the key.** It gave this person the first name of another customer.

So there is a seventh way, **messages, then lineage**: look for the person in everybody's messages first, and then make again whatever came from any message that changed. And
three corrections: a home in common no longer counts as the same name, the key knows whose message each line of the index is, and in a card the first name alone is its customer's.

The judge is set again with the same 40 people. The seven ways are measured with 100 people that weren't in the first round, with the same decision rule. The 30 people erased in a row
use the way that wins.

**A correction while the second round was running** (28 December, 27 people measured). The seventh way had left three pieces and I read them. All three named another customer: they were digests
made again from messages that no longer said anything about the person. So the key now follows the logic: a piece made again only from messages that don't name somebody can't name them. The ways of
erasing, the judge and the people were not touched, and what the models had answered was counted again.
