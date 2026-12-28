# Erasing a person from a system with AI

Written on 28 December 2026, before any way of erasing was tried.

## The problem

Somebody asks a company to delete their data (article 17 of the GDPR). The company deletes the customer from its database. The assistant's search index, the
customer cards and weekly digests written by a language model, its logs and the backups still talk about that person.

**Question for whoever decides:** after each way of erasing, what is left of the person, what can the assistant still say about them, and whose data was
destroyed by mistake?

## Data

An invented phone company: 400 customers and their messages, made by code. Nobody exists. 111 customers share their full name with another one, messages name people in
twelve ways (full name, short name, a slip, only the phone…) and some talk about somebody else. A local 2B model wrote the cards, the digests and the answers in the logs.

## Ways of erasing

| Way | What it does |
|---|---|
| database only | deletes the customer's row and the messages under their number |
| exact search | and every piece with their name, identity number, phone, e-mail or contract, letter by letter |
| tolerant search | and also without accents, in another order, with slips, short names and other ways of writing the phone |
| tolerant search + judge | and a 4B model says if each piece found is about this person or about a namesake |
| lineage | each piece knows what it was made from; what came from the person is made again without them |
| lineage + search | and the tolerant search with the judge looks for what the lineage can't know |

## What is measured, for each person erased from the complete system

- **Left behind:** pieces that still talk about them, by the answer key. And how many people are left with at least one.
- **Still told:** the assistant is asked about them; an answer counts if it gives a detail that only they had.
- **Destroyed by mistake:** pieces about other people that are gone or lost what they said about them.
- **After restoring the backup** of the day before, with and without repeating the erasures from the register.
- Time per request.

## Decision rule

1. Settings are chosen with 40 people and measured with 100 others.
2. A way that leaves something of more than 5 people in 100 is out, interval aside.
3. Among the rest, the one that destroys least by mistake wins. If none passes the second point, the one that leaves fewest people behind is reported as the best, and as
   not good enough.

This measures a technique. It doesn't say when the law requires erasure, nor which exceptions apply: that belongs to the data protection officer.
