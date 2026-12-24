# Outside records

Files that don't come from the Township. Every row taken from here is labelled *outside record* wherever it is shown.

| What | Where | In git |
|---|---|---|
| ELEC contributions and campaign totals | this folder | yes |
| Essex County election results | `elections/` | yes |
| Financial Disclosure Statements (PDF) | `fds/` | no: they print children's names |
| Business-ownership exports (below) | `ownership/`, copied there by the importer | no: they print home addresses |

## Business-ownership exports

Download the file yourself, then run its command from the repository folder. Each command also rebuilds the ownership tables. After that,
`python report_ownership.py` rewrites the reports.

| Source | Command |
|---|---|
| NJ DORES business records | `python boc_ownership.py --import-dores FILE` |
| NJ ELEC Form BE | `python boc_ownership.py --import-elec-be FILE` |
| Essex County Clerk trade names | `python boc_ownership.py --import-dba FILE` |
| NJ ABC retail licensees | `python boc_ownership.py --import-abc FILE` |
| MOD-IV property list | `python boc_ownership.py --import-modiv FILE` |

Rules for every file:

- Save it as `.csv`, tab-separated `.txt` or `.xlsx`. Open an old `.xls` in a spreadsheet program and save it again first.
- One row per record. Title lines above the headings are fine. Column order doesn't matter, and extra columns are ignored.
- The same file is never read twice (SHA-256).
- Not stored: owners' and officers' home addresses, phone numbers, e-mail addresses and Social Security numbers.
- **These importers have only been tested on made-up files.** If a real export uses headings the importer doesn't know, it stops and shows
  the first row. Rename the heading to one listed below and run it again.

### 1. NJ DORES (Division of Revenue and Enterprise Services)

1. Go to the State's business records service: <https://www.njportal.com/DOR/BusinessNameSearch>.
2. Search by business name, entity ID, principal's name or registered agent. A principal or agent search shows every business that person
   is on record for.
3. The free search shows the name, ID, city, type and formation date. Officers and the registered agent are in the status report, which
   costs $5.00 plus a $1.25 online fee ([fee list](https://www.nj.gov/treasury/revenue/fees.shtml)).
4. The search has no export button that I could confirm. Copy the results, or the facts in the status report, into a spreadsheet.

Columns: `Business Name` (required), `Entity ID`, `Type`, `Status`, `Formation Date`, `Registered Agent`, `Registered Office`, `Business Address`,
`Mailing Address`, `Principal Name`, `Title`, `Ownership %`. Use one row per principal. An officer isn't stored as an owner unless the title says so.

### 2. NJ ELEC Form BE (Business Entity Annual Statement)

Firms with $50,000 or more a year in public contracts file this form ([ELEC pay-to-play](https://www.elec.nj.gov/pay2play/p2p.html),
[the form](https://www.elec.nj.gov/download/ptp/Form_BE.pdf)).

1. Open ELEC's pay-to-play page and search the Business Entity Annual Statements by firm name.
2. ELEC refuses automated access, so this needs a browser. If there is no download, copy the rows into a spreadsheet.

Columns: `Business Name` (required), `Year`, `Public Entity`, `Contract Amount`, `Officer Name`, `Title`, `Ownership %`, `Recipient`,
`Contribution Amount`, `Contribution Date`. Firms are kept if they are already on file or if the row names Nutley.

### 3. Essex County Clerk trade names (DBA)

1. Trade names are filed with the County Clerk: <https://www.essexclerk.com/Services/13>.
2. Look up the trade name there or ask the Clerk's office for a copy.
3. Type the results into a spreadsheet.

Columns: `Trade Name` and `Owner Name` (both required), `Filing Date`, `Business Address`, `File Number`. Separate several owners with `;`.

### 4. NJ ABC retail licensees

1. The Division of Alcoholic Beverage Control publishes a Retail Licensee Listing. The State Library keeps a copy:
   <https://dspace.njstatelib.org/items/b308dbab-c06b-4bf1-a77f-16b4178d89b7/full>.
2. Save it as `.xlsx` or `.csv`. If it is a PDF, copy the table into a spreadsheet.

Columns: `License Number` and `Licensee Name` (both required), `Trade Name`, `Address`, `City`, `Zip`, `Status`. Only licence numbers starting `0716`
(Essex County, Nutley) are kept.

### 5. MOD-IV property list and tax-bill addresses

1. The State's parcel downloads **leave out owners' names** (<https://nj.gov/njgin/edata/parcels/>), so they won't do.
2. Use the county tax board's tax list search, choose Nutley (district `0716`), and export or copy the results. The State's
   [search guide](https://www.nj.gov/treasury/taxation/pdf/lpt/Tax_List_Search_Public_Webpage.pdf) shows how, and the
   [layout](https://www.nj.gov/treasury/taxation/pdf/lpt/MODIVLayoutandDescrip.pdf) explains the columns.

Columns: `Block`, `Owner Name` and `Owner Street` (all required), `District`, `Lot`, `Class`, `Property Location`, `City`, `Zip`. A business owner is
stored with its mailing address, so it can be matched to vendors at the same address. A private owner is stored by name, block and lot only.
