-- The five suggested queries, rewritten to fit this database (data/boc.sqlite3), and a sixth I added.
-- As they were sent, all five stop with an error, because they use column names this database doesn't have.
-- How to run one: open data/boc.sqlite3 in any SQLite program and paste the query.
-- research/build_research.py also runs all six, on the repaired payments, and checks how many rows each returns.
-- A row is a place to look. Read the bill list, agenda and minutes behind it before you say anything about it.
-- The results name private people too (refunds, small repayments). Don't publish them without reading them first.

-- QUERY 1: orders to one vendor placed close together, each at or under Nutley's own bid limit, together over it
WITH lines AS (
  SELECT vendor, po_number, amount, meeting_date,
         SUBSTR(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(UPPER(vendor),' ',''),'.',''),',',''),'-',''),'&',''),'''',''),'LLC',''),'INC',''),'CORP',''),1,14) AS vkey
  FROM payments
  WHERE po_number GLOB '[0-9][0-9]-[0-9][0-9][0-9][0-9][0-9]'
), orders AS (
  SELECT vkey, MIN(vendor) AS vendor, po_number, SUBSTR(po_number,1,2) AS yr, CAST(SUBSTR(po_number,4) AS INTEGER) AS num,
         ROUND(SUM(amount),2) AS total, MIN(meeting_date) AS first_paid, MAX(meeting_date) AS last_paid,
         CASE WHEN po_number < '17-03700' THEN 17500      -- until the vote of November 8, 2017
              WHEN po_number < '25-02922' THEN 30000      -- until the limit rose, effective September 16, 2025
              ELSE 53000 END AS bid_limit
  FROM lines GROUP BY vkey, po_number HAVING SUM(amount) >= 500
), marked AS (
  SELECT *, CASE WHEN num - LAG(num) OVER (PARTITION BY vkey, yr ORDER BY num) <= 10 THEN 0 ELSE 1 END AS starts FROM orders
), grouped AS (
  SELECT *, SUM(starts) OVER (PARTITION BY vkey, yr ORDER BY num) AS grp FROM marked
)
SELECT MIN(vendor) AS vendor, COUNT(*) AS orders_in_group, GROUP_CONCAT(po_number || ' $' || total, '; ') AS orders,
       ROUND(SUM(total),2) AS together, MAX(bid_limit) AS bid_limit, MIN(first_paid) AS first_paid, MAX(last_paid) AS last_paid
FROM grouped GROUP BY vkey, yr, grp
HAVING COUNT(*) > 1 AND MAX(total) <= MAX(bid_limit) AND SUM(total) > MAX(bid_limit)
ORDER BY together DESC;

-- QUERY 2: vendors with two or more larger orders in one order year, none over Nutley's limit, together over it, and how often an agenda names them
WITH orders AS (
  SELECT MIN(vendor) AS vendor, SUBSTR(REPLACE(REPLACE(UPPER(vendor),'.',''),',',''),1,12) AS name12, po_number, '20' || SUBSTR(po_number,1,2) AS yr, SUM(amount) AS total,
         CASE WHEN po_number < '17-03700' THEN 17500 WHEN po_number < '25-02922' THEN 30000 ELSE 53000 END AS bid_limit
  FROM payments WHERE po_number GLOB '[0-9][0-9]-[0-9][0-9][0-9][0-9][0-9]' GROUP BY name12, po_number
)
SELECT o.vendor, o.yr AS order_year, COUNT(*) AS orders, SUM(o.total >= 0.4 * o.bid_limit) AS larger_orders,
       ROUND(SUM(CASE WHEN o.total >= 0.4 * o.bid_limit THEN o.total ELSE 0 END),2) AS larger_orders_total, ROUND(SUM(o.total),2) AS year_total, MAX(o.bid_limit) AS bid_limit,
       (SELECT COUNT(*) FROM agenda_items a WHERE UPPER(REPLACE(REPLACE(a.description,'.',''),',','')) LIKE '%' || o.name12 || '%'
         AND a.meeting_date BETWEEN (CAST(o.yr AS INTEGER) - 1) || '-01-01' AND o.yr || '-12-31') AS agenda_items_naming_it
FROM orders o GROUP BY o.name12, o.yr
HAVING MAX(o.total) <= MIN(o.bid_limit) AND larger_orders >= 2 AND larger_orders_total > MAX(o.bid_limit)
ORDER BY agenda_items_naming_it, larger_orders_total / MAX(o.bid_limit) DESC;

-- QUERY 3: agenda items to read by hand. One item can carry more than one flag
SELECT meeting_date, measure_id, sponsor, description, source_file, page_number,
       LOWER(description) LIKE '%change order%' AS change_order,
       (LOWER(description) LIKE '%emergency%' AND LOWER(description) NOT LIKE '%emergency temporary%' AND LOWER(description) NOT LIKE '%emergency medical%'
         AND LOWER(description) NOT LIKE '%emergency management%' AND LOWER(description) NOT LIKE '%emergency vehicle%') AS emergency_purchase,
       (LOWER(description) LIKE '%sole source%' OR LOWER(description) LIKE '%proprietary%') AS sole_source,
       (LOWER(description) LIKE '%unspecifiable%' OR LOWER(description) LIKE '%(eus)%') AS extraordinary_service,
       (LOWER(description) LIKE '%non-fair%' OR LOWER(description) LIKE '%non fair%' OR LOWER(description) LIKE '%non-open%') AS no_bid
FROM agenda_items
WHERE change_order OR emergency_purchase OR sole_source OR extraordinary_service OR no_bid
ORDER BY meeting_date DESC;

-- QUERY 4: bill lists whose printed total differs from the lines read from the page
SELECT meeting_date, source_file, stated_total, parsed_total, ROUND(stated_total - parsed_total, 2) AS gap, status
FROM bill_lists WHERE stated_total IS NULL OR ABS(stated_total - parsed_total) > 1
ORDER BY ABS(gap) DESC;

-- QUERY 5: firms on both the gift reports and the bill lists. Each firm's payments are counted once
SELECT name_key, COUNT(DISTINCT member_key) AS commissioners, GROUP_CONCAT(DISTINCT member_key) AS who, ROUND(SUM(contributed),2) AS gifts, MIN(first_contribution) AS first_gift,
       MAX(paid) AS paid_by_township, MIN(first_payment) AS first_paid, MAX(last_payment) AS last_paid, GROUP_CONCAT(DISTINCT match_basis) AS how_matched
FROM campaign_vendor_matches WHERE individual = 0
GROUP BY name_key ORDER BY paid_by_township DESC;

-- QUERY 6 (added): orders numbered one or two apart, from two different vendors, in the same department, each within the limit and together over it
WITH orders AS (
  SELECT MIN(vendor) AS vendor, SUBSTR(REPLACE(REPLACE(REPLACE(UPPER(vendor),' ',''),'.',''),',',''),1,9) AS vkey, po_number, SUBSTR(po_number,1,2) AS yr, CAST(SUBSTR(po_number,4) AS INTEGER) AS num,
         ROUND(SUM(amount),2) AS total, MAX(meeting_date) AS last_paid,
         CASE MAX(COALESCE(SUM(public_affairs),0), COALESCE(SUM(revenue_finance),0), COALESCE(SUM(public_safety),0), COALESCE(SUM(public_works),0), COALESCE(SUM(parks_property),0), COALESCE(SUM(water_sewer_utility),0))
              WHEN 0 THEN '' WHEN SUM(parks_property) THEN 'Parks' WHEN SUM(public_works) THEN 'Public Works' WHEN SUM(public_safety) THEN 'Public Safety'
              WHEN SUM(revenue_finance) THEN 'Finance' WHEN SUM(public_affairs) THEN 'Public Affairs' ELSE 'Water' END AS dept,
         CASE WHEN po_number < '17-03700' THEN 17500 WHEN po_number < '25-02922' THEN 30000 ELSE 53000 END AS bid_limit
  FROM payments WHERE po_number GLOB '[0-9][0-9]-[0-9][0-9][0-9][0-9][0-9]' GROUP BY po_number
)
SELECT a.dept, a.po_number AS order_1, a.vendor AS vendor_1, a.total AS amount_1, b.po_number AS order_2, b.vendor AS vendor_2, b.total AS amount_2,
       ROUND(a.total + b.total,2) AS together, a.bid_limit, a.last_paid AS paid_1, b.last_paid AS paid_2
FROM orders a JOIN orders b ON a.yr = b.yr AND b.num BETWEEN a.num + 1 AND a.num + 2 AND a.dept = b.dept AND a.vkey <> b.vkey
WHERE MIN(a.total, b.total) >= 0.27 * a.bid_limit AND MAX(a.total, b.total) <= a.bid_limit AND a.total + b.total > a.bid_limit
ORDER BY a.po_number;
