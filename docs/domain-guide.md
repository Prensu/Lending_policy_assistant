# The domain: bank lending policy

Read this before you design anything. The documents in `documents/` are masked copies of real policy papers: the bank, the people and the branding are replaced. Keep them inside the course: do not post or share them.

## Who writes what
| Term | Meaning |
|---|---|
| **NRB** | Nepal Rastra Bank, the central bank. Its directives bind every bank |
| **Board** | The bank's board of directors. It approves policies |
| **Product paper** | The rule book for one loan product: who can borrow, how much, for how long, against what security, which documents |
| **Memo** | A note to the board asking it to approve something. Usually says what changes and why |
| **Amendment** | A change to specific clauses of a paper, without reissuing the paper |

## The document set
| File | What it is | State |
|---|---|---|
| `home-loan-v7.pdf` | Home Loan product paper | In force |
| `home-loan-v7-approval-memo.pdf` | Memo putting version 7 to the board | Background |
| `home-loan-amendment.pdf` | Memo changing clauses of the Home Loan paper | Dated January 2026; approval not recorded on it |
| `securities-loan-v7.pdf` | Margin Lending paper (loans against shares) | Replaced |
| `securities-loan-v8.pdf` | The same product, renamed Securities Loan | In force |
| `securities-loan-v8-memo.pdf` | Memo explaining the changes from 7 to 8 | Background |

`documents/manifest.json` holds each document's version, status, dates and what it amends.

## How to read them
- The same product can change name between versions.
- A newer version **replaces** the whole paper. An amendment changes **some clauses**; the rest of the paper still applies.
- To answer "what is the rule?", ask first: **for which date?**
- A memo's change table shows the old wording beside the new one. Check which column you are reading.
- Clause numbers are how people cite these papers. A citation needs document, version and clause.
- Where a paper says "as per the standard tariff" or "as guided by NRB", the number is **not in the document**. The right answer is to say so.

## Terms you will meet
| Term | Meaning |
|---|---|
| **Collateral / security** | What the bank can sell if the loan is not repaid |
| **LTV** | Loan to Value: the loan as a share of the collateral's value |
| **Drawing power** | How much the borrower may use, based on the current value of pledged shares |
| **Margin call** | The bank asks for more security or repayment because the shares fell in value |
| **Promoter shares** | Shares held by a company's founders, with restrictions on sale |
| **Moratorium** | A period before normal repayment starts |
| **EMI / EQI** | Equated monthly / quarterly instalment |
| **Overdraft / demand loan** | A revolving credit line / a loan repayable on demand |
| **BFI** | Bank or financial institution |
| **NPA** | Non-performing assets: the share of loans not being repaid |
| **NRN** | Non-resident Nepali |
| **CEO, DCEO, DGM** | Chief executive, deputy chief executive, deputy general manager |
| **RMC** | Risk Management Committee |
| **NPR, million** | Nepalese rupees; 1 million = 10 lakh |
| **2082/83** | A fiscal year in the Bikram Sambat calendar, roughly mid-2025 to mid-2026 |
