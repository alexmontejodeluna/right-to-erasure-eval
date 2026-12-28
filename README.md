# Can a company with an AI assistant forget a customer?

A customer asks a company to delete their data. The company deletes the row in the database. But its assistant has read that customer's messages: there are copies in the
search index, in the customer cards and digests that a language model wrote, in the old answers of the log and in last night's backup.

This measures what is left of a person after seven ways of erasing, and whose data is destroyed by mistake. It also has a small service that does it and gives a certificate.

**[Try the demo (English and Spanish)](https://alexmontejodeluna.github.io/right-to-erasure-eval/)**: pick a customer, choose how to erase them and see which papers still name them.

![People still named, people the assistant still tells about, and other customers' mentions lost, for each way of erasing](docs/left.svg)

## What I found

I invented a phone company with 400 customers and erased 100 of them, one at a time, in each way.

<!-- ways -->
| Way of erasing | People still named, of 100 | The assistant still tells something | Other customers' mentions lost, per request | …outside the digests | Model time (median) |
|---|---:|---:|---:|---:|---:|
| Database only | 100 (96–100) | 77 (68–85) | 0.0 (0.0–0.0) | 0.0 | – |
| + exact search | 98 (93–100) | 9 (4–16) | 6.0 (4.5–7.8) | 1.5 | – |
| + search that forgives slips | 22 (14–31) | 0 (0–4) | 13.2 (10.8–16.0) | 4.2 | – |
| + a model for the doubts | 24 (16–34) | 0 (0–4) | 11.3 (9.3–13.6) | 3.0 | 0 s |
| Lineage | 28 (20–38) | 1 (0–5) | 4.7 (4.0–5.3) | 1.0 | 47 s |
| **Lineage, then search** | 3 (1–8) | 0 (0–4) | 6.5 (5.7–7.3) | 1.8 | 54 s |
| **Search messages, then lineage** | 0 (0–4) | 0 (0–4) | 6.9 (6.0–7.9) | 2.0 | 59 s |
<!-- /ways -->

In bold, the ways that left 5 people or fewer, the limit I had set. In brackets, 95% intervals.

- **Deleting the row changes almost nothing.** Afterwards all 100 people were still named somewhere, and the assistant still told something about 77 of them.
- **A search with the exact name and numbers** leaves 98 of the 100. It stops the assistant in most cases, so it looks as if it had worked.
- **A search that forgives slips goes too far and not far enough.** It still leaves 22: some messages only give a first name, and the model breaks names when it writes. It puts
  the surnames alone, or "a customer from Plaza de la Siesta". And it takes away 13 mentions of other customers with each request, 4 of them in messages, cards, index and logs. More than a quarter of the customers share their full name with somebody.
- **Asking a model who the note is about hardly helps.** The losses went from 13.2 to 11.3, and it left 24 people instead of 22. With a common name the questions to the model took up to 15 minutes.
- **Lineage works, but not alone.** Each piece keeps a list of the messages it was made from, so whatever came from this customer is made again without them, however the model wrote their
  name. Lineage alone leaves 28: it can't know that *somebody else's* message talks about them ("my partner, Pilar, has the same problem"). That needs a search.

### Two ways pass, and the rule and I don't agree

Searching at the end left 3 of 100, and the other one nobody (the interval reaches 3.6 in 100). By the rule that I wrote before measuring, "Lineage, then search" wins, because it loses fewer mentions of
others. The difference is small: the other one, searching everybody's messages first, loses 0.46 more mentions of other customers per request (0.00 to 0.95).

The service uses **search messages, then lineage**. That is my decision, not the rule's: if a customer's name is found in somebody else's message, the card and the digest written from that message have to
be written again too, and only this order does it. It takes 59 seconds of a small model on two CPU cores for half of the requests, and 3 minutes at most.

Most of those losses are in the digests: one written again without a customer also names other people. Their messages are still there.

### What was still there

- **A story under another name.** After the best way, the log still told the problem of 3 of the 100 people. The assistant had once given it to another customer by mistake, so no search for the right name can
  find it. Keep the assistant's log for a short time.
- **The backup.** I erased 30 people in a row and brought back the copy of the day before. 30 of the 30 came back. After repeating the erasures, none of the 30 was named anywhere. For that the company needs a
  register of who was erased, and it can't be a list of names: here it is a keyed hash of the customer number, with the
  key kept apart. It is still personal data, only much less exposed.
- **The file.** After a normal `DELETE` in SQLite, the identity number could still be read in the file for 52 of 60 people. With `PRAGMA secure_delete` it could be read for none.

## Use it

It works on a SQLite file with four tables: customers, messages, pieces, and which message each piece was made from. That last one has to be filled in when the piece is
written: afterwards it is too late.

```bash
pip install -e .
export ERASURE_KEY=...                     # 16 characters or more, kept apart from the register
erasure demo                               # the invented company, in company.db
erasure preview C0334                      # what it would touch, and the notes that a person has to look at
erasure erase C0334 --decided notes.json   # true or false for each of those notes; does it in one transaction and signs the certificate
erasure restored                           # after bringing back a backup: repeats every erasure
```

- Without a model nothing is guessed. While there are doubtful notes it erases nothing: a person says which ones are about the customer. The digests and the cards of others only lose the sentences that could
  be theirs. With `--model http://localhost:8080` a local model decides the doubts and writes those texts again.
- The certificate says how many messages and pieces were removed or written again in each store, and how many still name the person. It doesn't say who it was.
- The same is an HTTP service with a token: `docker build -t erasure .` and `docker run -p 8095:8095 -v ./data:/data -e ERASURE_KEY -e ERASURE_TOKEN erasure`.

## Why this matters

Under article 17 of the GDPR people can ask for this. In February 2026 the European data protection authorities [published what they found](https://www.edpb.europa.eu/system/files/2026-02/edpb_cef-report_2025_right-to-erasure_en.pdf)
after asking 764 organisations how they answer: among other problems, no internal procedure and backups left out without a reason. They recommend mapping where the data is and being able to show that it was
deleted. A system with AI adds more places to that map.

This measures a technique. It doesn't say when a company has to erase, nor what it may keep: that belongs to the data protection officer.

## How far to trust it

- **It took two rounds.** The way that won left 5 of 100 people in the first round, just at the limit. Read one by one, of the 6 pieces 2 were theirs, 3 named another customer and 1 can't be known. That gave me the last
  way and three corrections, and I measured everything again with 100 people that weren't in the first round. The tables of the first are in [`results/first`](results/first).
- **I corrected the answer key while the second round was running.** It said that the best way had left names, and they were other customers'. The rule now is that a digest made again from messages that
  don't mention somebody can't name them. As a check without the key, I looked for the name, numbers, e-mail and address of each person in everything that remained. There was nothing that a namesake didn't explain.
- **The key misses stories, not names.** In 50 pieces where the key finds nobody, it had missed no name, but 6 told the problem in other words, without saying whose it was. An AI
  assistant did these readings, not a second person.
- **The company is invented, and tidy.** Real messages are longer and people name each other in worse ways. What travels is the order of the ways, not the figures.
- **One small model wrote everything.** Qwen3.5 2B breaks more names than a large one would. The judge is the 4B model, erasing unless it was 95% sure that the note was about somebody else: that is what the 40
  people used to set it asked for.
- **Not covered:** a model trained with the customers' data, copies in other companies, and pictures or audio.

## Reproduce it

```bash
pip install -e ".[study]"
python -m erasure.derive all                               # what the AI wrote; needs llama-server with the 2B model on port 8080
python -m erasure.study design                             # the judge; and the 4B model on port 8081
python -m erasure.study test
python -m erasure.study restore "messages, then lineage"
python -m erasure.study restore "lineage + search" restore_rule
python -m erasure.study remains && python -m erasure.study scan "messages, then lineage"
python -m erasure.demo && python -m erasure.report --write
```

On two CPU cores it takes about nine hours, and it goes on from where it stopped. The data, the ways, what is measured and the decision rule were published before each round:
[specs/spec.md](specs/spec.md) and the history of this repository.

| Where | What |
|---|---|
| [`world.py`](src/erasure/world.py), [`derive.py`](src/erasure/derive.py) | the invented company and what the AI makes out of it |
| [`names.py`](src/erasure/names.py), [`judge.py`](src/erasure/judge.py) | finding a person in a text, and telling them from a namesake |
| [`erase.py`](src/erasure/erase.py) | the seven ways of erasing |
| [`store.py`](src/erasure/store.py), [`desk.py`](src/erasure/desk.py), [`register.py`](src/erasure/register.py) | the service: database, requests and certificates |
| [`key.py`](src/erasure/key.py), [`study.py`](src/erasure/study.py) | the answer key and the measurements |
| [`report.py`](src/erasure/report.py) | fails in CI if a figure of this page doesn't match the results |

## Data and licence

Code and invented data under MIT. Nobody in the data exists: the identity numbers have a wrong letter, the phones start with 100 and the e-mails end in example.com. The models are Qwen3.5 2B and 4B (Apache 2.0) and
multilingual-e5-small (MIT), downloaded and checked by SHA-256. Everything ran on a CPU, and no text left the computer.

— Alejandro Montejo de Luna
