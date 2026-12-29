# Further research, Dec 29, 2026

Two open items in `RESEARCH_BRIEF.md` can be advanced from records already on file and from public pages. The other four still need a request, a download, or a browser.

Township records and outside records are labelled. A match between two names is not treated as identity unless a record states the tie. Aye was 41,471 of 41,668 votes cast (aye, nay and abstain), or 99.5%:

```sql
SELECT vote, COUNT(*) FROM votes GROUP BY vote;
-- ABSENT 4516, ABSTAIN 176, AYE 41471, NAY 21
```

A yes vote on these firms shows what the rest of the Board's votes show.

## 1. What business Commissioner Petracco did with the Searle agency, and when it ended

**What changed.** The records still do not name the product, the policy, or who paid whom. They do show that Petracco last stated the business on Dec 5, 2017, that no later record says it ended, and that the Township kept awarding and paying the agency after that date, including after World Insurance bought it.

### Who the agency is

- **Township record.** Resolutions name "C. Walter Searle Insurance Agency LLC, 410 Franklin Avenue, Nutley, NJ 07110" as the firm that "has provided these services in the past" for insurance accident and safety review (`2015-03-03_minutes_Minutes_678cc1.pdf` p.36). Later awards add World Insurance: "C. Walter Searle Insurance Agency, LLC/World Insurance Associates, LLC" (`2024-10-15_minutes_BOC_Minutes_-_10-15-24_2fedb3.pdf` p.30).
- **Outside record.** World Insurance Associates LLC's own release: it "acquired C. Walter Searle Insurance Agency LLC ("C. Walter Searle") of Nutley, NJ on February 1, 2021." The same page says the agency provides "personal (auto, home), commercial (business, liability, workers comp, commercial auto), and life & health" insurance, and quotes "Robert Searle, President." [World Insurance release](https://www.worldinsurance.com/pr/acquires-c.-walter-searle-insurance-agency-of-nutley-nj).

### What Petracco said the business was

Township minutes, three statements, none naming a policy or a payment:

- Mar 3, 2015: "I abstain. I do some business with Searle Insurance." (`2015-03-03_minutes_Minutes_678cc1.pdf` p.8)
- Nov 23, 2015: "I will abstain. I do some business with Searle." (`2015-11-23_minutes_Minutes_4ac7be.pdf` p.77)
- Dec 5, 2017: "I have to abstain, only because I do business with Bobby Searle. And I have to say he does a fine job." (`2017-12-05_minutes_Minutes_b40fd2.pdf` p.20)

A search of every stored page for Petracco and Searle finds those three statements and no later one.

### When it ended

No record on file says the business ended.

- Last stated abstention: Dec 5, 2017, RES 267-17 (`2017-12-05_resolution_Resolutions_e26660.pdf` p.9).
- On Dec 6, 2016 Petracco voted aye on RES 308-16 and RES 309-16 with no reason given: "COMMISSIONER PETRACCO: Aye." (`2016-12-06_minutes_Minutes_211acd.pdf` p.42). A year later he again said he did business with Bobby Searle, so the 2016 aye does not show that the business had ended.
- From Nov 7, 2018 through Oct 7, 2025, on the Searle and World measures in `votes`, Petracco voted aye 12 times and was absent twice (Nov 14, 2022). On Oct 7, 2025: "COMMISSIONER PETRACCO: Aye." for the one-year extension with "Walter Searle Agency LLC/World Insurance Associates" (`2025-10-07_minutes_BOC_Minutes_-_10-7-25_3f4a51.pdf` p.42).
- Query:

```sql
SELECT meeting_date, measure_id, vote
FROM votes
WHERE commissioner='PETRACCO'
  AND (measure_summary LIKE '%Searle%' OR measure_summary LIKE '%World Insurance%')
ORDER BY meeting_date;
-- 27 rows: AYE 17, ABSTAIN 7, ABSENT 3
-- abstentions: 2010-05-18, 2013-05-07, 2014-02-04, 2015-03-03 (two), 2015-11-23, 2017-12-05
-- from 2018-01-01: AYE 12, ABSENT 2
```

- On Apr 6, 2010, RES 94-10, the minutes record "Commissioner Petracco? (No audible response.)" (`2010-04-06_minutes_Minutes_8d93c5.pdf` p.30). The `votes` table has no Petracco row for that measure.

### What the Township paid, and the gifts

- **Township record.** Bill lists pay Searle spellings from Jan 5, 2016 through Jan 6, 2026: 18 lines, $110,765.00. The last line is "C. WALTER SEARLE INS. AGENCY 10,000.00" (`2026-01-06_bill_list_BOC_Bill_List_-_1-6-26_666ea6.pdf` p.4).

```sql
SELECT COUNT(*), ROUND(SUM(amount),2), MIN(meeting_date), MAX(meeting_date)
FROM payments WHERE vendor_key LIKE '%SEARLE%';
-- 18, 110765.0, 2016-01-05, 2026-01-06
```

- **Outside record, ELEC.** Three gifts to Petracco totalling $1,200, all after the last stated abstention: C WALTER SEARLE INSURANCE, $500, Jan 5, 2018 (row 488); Maureen Searle, employer C. WALTER SEARLE INSURANCE AGENCY, $500, Oct 19, 2023 (row 458) and $200, Mar 28, 2024 (row 457). The name, town and employer match the agency. No Township record says these givers are the same people Petracco meant by "Bobby Searle."

### Disclosures

**Outside record.** Petracco's statements on file are for 2020 (`FDSFiles_19.pdf` pp.52-54) and 2026 (`FDSFiles_13.pdf` pp.41-43). Income and business interest: Petracco and Sons Deli, and rentals. Neither statement names Searle or World. A disclosure lists income over $2,000 and business interests. Buying insurance would not appear there.

### Facts for, and facts against, a continuing tie

**For.** Petracco said he did business with the agency. He stopped abstaining after 2017 and later voted aye, including after the 2021 sale to World. The Township still paid the Searle name in Jan 2026. Searle-named givers gave him $1,200 after 2017.

**Against.** No record names the product or says who paid whom. The 2020 and 2026 disclosures list the deli and rentals. The contracts after 2018 are described as fair and open. Aye is the usual vote. The agency's sale in 2021 could have changed who a customer dealt with; no record says whether Petracco's business continued with World. On Dec 6, 2016 he voted aye while, a year later, he still said he did business with the agency, so an aye and a stated business have sat together before.

### What would settle it

Petracco's disclosures for 2015-2019 and 2021-2025; the agency's policies or invoices naming him or Petracco and Sons; and an OPRA request for those records. The ready-to-send drafts in `reports/opra_requests.md` were not sent.

## 2. Which owner of 777 Nutley, LLC is Commissioner Tucci's brother

**What changed.** Earlier reports said no record named which owner is the brother. Township minutes from 2008, 2012 and 2016 name Commissioner Tucci's brother as Gerard. The Planning Board form lists Gerard Tucci as a 25% owner of 777 Nutley, LLC. No 2025 record uses both the word "brother" and the name Gerard Tucci. The commissioner also has a son named Gerard.

### What the commissioner said in 2025

Township minutes, Sep 16, 2025 (`2025-09-16_minutes_BOC_Minutes_-_9-16-25_c9bd55.pdf` pp.48-49):

- "I have no interest whatsoever in that building, okay? I have not profited from it. I had no participation in it."
- "I have a brother who is part of an investment group who actually purchased that property, along with 800 Bloomfield Avenue and the parking lot on the corner."
- Ms. Bozza: "So your brother -- then, basically owns the property?" Commissioner Tucci: "He is one of the investors -- of the property."

On Jan 7, 2025 he abstained on Ordinance 3575 and Resolution 1-25 with the word "Abstain" and no reason on that roll call (`2025-01-07_minutes_BOC_Meeting_Minutes_-_1-7-25_414b6d.pdf` p.24). He abstained again on RES 379-25, the fee refund to 777 Nutley, LLC (`2025-12-16_resolution_BOC_Resolutions_-_12-16-25_81f7ef.pdf` p.52).

### Who the owners are

- **Township record.** The Planning Board attachment lists 777 Nutley LLC owners over 10%: Robert Grogan 25%, Gerard Tucci, Charles Gambino 25%, John Canella. The stored page text reads "Interest _ 29%" for Gerard Tucci and John Canella; the earlier ownership table records that the page shows 25% and the scan's hidden text says 29% (`2025-08-27_planning_board_Planning_Board_attachment_777-789_Bloomfield_Avenue_5ad221.pdf` p.2).
- **Township record.** Planning Board minutes: counsel "introduced Mr. Gerard Tucci as the representative for the owners" and names "the current owners, (Gerard Tucci, Robert Grogan, John Canella, and Charles Gambino" (`2025-08-27_planning_board_Planning_Board_minutes_PB_Minutes_-_8-27-25_c1e1a3.pdf` p.2). The stored text has OCR slips on two of those names.
- **Outside record.** Essex County Register instrument 2026000770: Gerard Tucci signed as managing member of 777 Nutley, LLC and of 413 Nutley, LLC. The ownership table records: "Its owners' shares are not in any record opened" for 413 Nutley, LLC.
- **Township record.** The same Planning Board attachment lists "413 NUTLEY LLC" at "P.O. BOX 295 FLORHAM PARK, NJ 07932" for 413 Kingsland Street (same file, pp.16, 18, 22). Robert Grogan's address on the 777 form is the same post-office box. That is an address match, not a statement of 413's members.
- **Outside record.** The Register's index for instrument 2026041811 names "GROGAN ROBERT (MANAGER)" for 800 Nutley, LLC. The paper itself was not opened. No record opened lists Gerard Tucci as an owner of 800 Nutley, LLC. The commissioner said the brother's group also bought 800 Bloomfield Avenue.

The other three named owners of 777 Nutley, LLC — Grogan, Gambino and Canella — have no gift in the ELEC file under those surnames, and no Township record calls any of them the commissioner's brother.

### Township records that name the brother

These are Township minutes. The speaker is Commissioner or Mayor Mauro Tucci.

- May 20, 2008: "my immediate family - my wife, Linda, all of my children, three of which are with me today, Gina, Josephine, and Gerard". Later on the same page: "One sibling in particular who I need to thank ... the baby of our family, Gerard" (`2008-05-20_minutes_Minutes_19e5f3.pdf` p.17). The same speech names a child Gerard and a sibling Gerard.
- Feb 7, 2012: "my children, Gina (ph.), Josephine (ph.), Gerard". Then: "I have two wingmen: my brothers. Gerard I don't know where he is there he is right there. He's the smiling one. And my brother Tom." (`2012-02-07_minutes_Minutes_41e94f.pdf` pp.9-10)
- May 15, 2012: "my brother, Gerard, who is wise beyond his years. He's not only my brother and my partner, but he's also my friend" (`2012-05-15_minutes_Minutes_02b658.pdf` p.68). The page before lists children including Gerard (`p.67`).
- May 17, 2016: "I have two right hand men, and they're both my brothers, Gerard and Tommy." (`2016-05-17_minutes_Minutes_22cd74.pdf` p.62)

The other brother named in those minutes is Tom or Tommy. He is not one of the four owners on the 777 form.

### Other records that use the name Gerard Tucci

- **Township record.** Jun 9, 2009, RES 171-09 refunds $1,150 to "GERARD TUCCI" for 347-351 Passaic Avenue. "Commissioner Tucci Abstained" (`2009-06-09_minutes_Minutes_ea6dd5.pdf` p.10). The minutes do not say why.
- **Township record.** Oct 7, 2014, RES 232-14 honours "2014 Italian Business Leader, Gerard Tucci". Commissioner Tucci voted aye (`2014-10-07_minutes_Minutes_3abe51.pdf` pp.72, 111).
- **Outside record, ELEC.** GERARD TUCCI, NUTLEY TOWN, employer NEWARK POOL COMPANY LLC or NEWARK POOLS, occupation BUSINESS OWNER on the 2012 row: 6 gifts, $2,385, to TUCCI, MAURO G, May 10, 2012 to Feb 3, 2016 (rows 1240, 1188, 1185, 1186, 1184, 1187). Name, town and employer match. The last gift is years before the 2023 purchase from Roche.
- **Outside record.** Commissioner Tucci's 2020 disclosure lists "Nutley Pool and Spa" as income and "Newark Pool Co. DBA Nutley Pool and Spa" as a business interest (`FDSFiles_20.pdf` pp.9-11). The Township biography says "Mauro is also a local businessman at Nutley Pool and Spa" ([commissioner page](https://www.nutleynj.org/commissioner-mauro-g-tucci)). The 2012 minutes call brother Gerard "my partner." No record opened says the ELEC giver, the 2009 applicant and the 777 owner are one person.
- **Outside record.** TAPinto, Oct 21, 2021, lists "Mr.Tucci's children Tom Tucci, Michele Pucci, Cathie Soriano, Mauro Tucci and Gerard Tucci" at the dedication for Thomas J. Tucci Sr. The same article says "His sons are Thomas Tucci, Jr. and Nutley Mayor Mauro Tucci." [TAPinto](https://www.tapinto.net/towns/verona-and-cedar-grove/sections/essex-county-news/articles/thomas-j-tucci-sr-playground-dedicated-in-cedar-grove). Patch, Jan 31, 2013, says Thomas Tucci "is the brother of Nutley township commissioner Mauro Tucci" ([Patch](https://patch.com/new-jersey/belleville/nutley-resident-nominated-to-pvsc)).

### What the name match rests on

| Link | What it rests on |
|---|---|
| A brother is one of the investors | The commissioner's own words, Township minutes, Sep 16, 2025 |
| The brother is named Gerard | Township minutes, 2008, 2012 and 2016, naming brother Gerard and brother Tom or Tommy |
| The 777 owner is Gerard Tucci | Planning Board form and minutes, Township records, 2025 |
| The 777 owner Gerard Tucci is the brother | The three rows above, plus the outside TAPinto list of Thomas Sr.'s children. No 2025 record says "my brother Gerard Tucci." The commissioner also has a son Gerard, named in the 2008 and 2012 minutes. |
| ELEC giver GERARD TUCCI is that brother | Name, Nutley, and Newark Pools employer. No record on file states the tie. |

### Facts for, and facts against, Gerard Tucci as the brother in the group

**For.** The commissioner said a brother is one of the investors. The only Tucci among the four owners over 10% is Gerard Tucci. Township minutes name a brother Gerard. The other brother named in those minutes, Tom or Tommy, is not on the ownership form. TAPinto lists Gerard and Mauro as children of the same father. The commissioner abstained on the purchase and on the fee refund.

**Against.** No 2025 record names Gerard as the brother. The commissioner has a son Gerard. The 777 form does not list a relationship. 413 Nutley, LLC's members are not in a record opened, beyond Gerard Tucci as managing member. 800 Nutley, LLC is indexed with Robert Grogan as manager; the brother's part in 800 Bloomfield Avenue is the commissioner's 2025 sentence, not an ownership form. A brother could in principle be an investor without being one of the four names over 10%; no record says that happened. The commissioner said he had "absolutely nothing to do with" the purchase and "no interest whatsoever in that building."

### What would settle it

A Township or Planning Board record that names the brother; the 413 Nutley, LLC and 800 Nutley, LLC ownership statements; and the purchase agreement. NJ DORES status reports list officers and cost a fee; they were not bought. The free name search does not list LLC members.

## 3. The other open items

- **Ownership statements and pay-to-play certifications.** Drafts remain in `reports/opra_requests.md`. None was sent.
- **State business, liquor, Form BE, trade-name and property exports.** None is in `data/outside/ownership/`. The steps are still in `data/outside/README.md`.
- **Mayor's appointment letters.** OPRA. Not sent.
- **Zoning Board disclosures, 2021-2025.** The DCA search page asks for a security code before a download ([FDS search](https://fds.dca.nj.gov/njdca_prod/fdssearch.aspx)). The statements were not retrieved.
