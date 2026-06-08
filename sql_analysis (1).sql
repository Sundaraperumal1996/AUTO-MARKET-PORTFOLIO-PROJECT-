-- ================================================================
-- AUTO MARKET PORTFOLIO PROJECT — SQL ANALYSIS
-- Database: SQLite (autos_clean.csv loaded as 'autos' table)
-- Purpose: Deep business intelligence using SQL
-- ================================================================

-- ────────────────────────────────────────────────────────────────
-- QUERY 1: AGGREGATIONS — Brand Performance Summary
-- Business Question: Which brands dominate the market by volume and value?
-- Technique: GROUP BY + multiple aggregations
-- ────────────────────────────────────────────────────────────────
SELECT
    brand,
    COUNT(*)                                    AS total_listings,
    ROUND(AVG(price_clean), 0)                  AS avg_price,
    ROUND(MEDIAN(price_clean), 0)               AS median_price,
    ROUND(MIN(price_clean), 0)                  AS min_price,
    ROUND(MAX(price_clean), 0)                  AS max_price,
    ROUND(AVG(odometer_km), 0)                  AS avg_mileage_km,
    ROUND(AVG(car_age), 1)                      AS avg_age_years,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 2) AS market_share_pct
FROM autos
GROUP BY brand
HAVING COUNT(*) >= 100
ORDER BY total_listings DESC
LIMIT 15;

-- ────────────────────────────────────────────────────────────────
-- QUERY 2: WINDOW FUNCTIONS — Price Ranking Within Brands
-- Business Question: Which models are priced highest within their brand?
-- Technique: RANK() OVER PARTITION BY
-- ────────────────────────────────────────────────────────────────
WITH model_stats AS (
    SELECT
        brand,
        model,
        COUNT(*)                    AS listings,
        ROUND(AVG(price_clean), 0)  AS avg_price
    FROM autos
    WHERE model != 'unknown'
    GROUP BY brand, model
    HAVING COUNT(*) >= 30
),
ranked AS (
    SELECT *,
        RANK() OVER (PARTITION BY brand ORDER BY avg_price DESC) AS price_rank_in_brand,
        ROUND(avg_price - AVG(avg_price) OVER (PARTITION BY brand), 0) AS vs_brand_avg
    FROM model_stats
)
SELECT brand, model, listings, avg_price, price_rank_in_brand, vs_brand_avg
FROM ranked
WHERE price_rank_in_brand = 1
ORDER BY avg_price DESC
LIMIT 15;

-- ────────────────────────────────────────────────────────────────
-- QUERY 3: WINDOW FUNCTIONS — Running Total & Cumulative Share
-- Business Question: What percentage of total listings do the top brands hold?
-- Technique: SUM() OVER ORDER BY (running window)
-- ────────────────────────────────────────────────────────────────
WITH brand_counts AS (
    SELECT brand, COUNT(*) AS listings
    FROM autos
    GROUP BY brand
    ORDER BY listings DESC
    LIMIT 15
)
SELECT
    brand,
    listings,
    ROUND(listings * 100.0 / SUM(listings) OVER(), 2)            AS share_pct,
    ROUND(SUM(listings) OVER (ORDER BY listings DESC) * 100.0
          / SUM(listings) OVER(), 2)                              AS cumulative_share_pct,
    SUM(listings) OVER (ORDER BY listings DESC)                   AS running_total
FROM brand_counts;

-- ────────────────────────────────────────────────────────────────
-- QUERY 4: JOINS — Damage vs No-Damage Price Comparison per Brand
-- Business Question: How much does damage discount vary by brand?
-- Technique: Self-join / conditional aggregation
-- ────────────────────────────────────────────────────────────────
SELECT
    brand,
    COUNT(*) FILTER (WHERE notRepairedDamage = 'nein')                   AS undamaged_listings,
    COUNT(*) FILTER (WHERE notRepairedDamage = 'ja')                     AS damaged_listings,
    ROUND(AVG(price_clean) FILTER (WHERE notRepairedDamage = 'nein'), 0) AS avg_price_undamaged,
    ROUND(AVG(price_clean) FILTER (WHERE notRepairedDamage = 'ja'), 0)   AS avg_price_damaged,
    ROUND(
        (AVG(price_clean) FILTER (WHERE notRepairedDamage = 'nein') -
         AVG(price_clean) FILTER (WHERE notRepairedDamage = 'ja'))
        * 100.0 /
        NULLIF(AVG(price_clean) FILTER (WHERE notRepairedDamage = 'nein'), 0),
        1
    )                                                                     AS damage_discount_pct
FROM autos
WHERE notRepairedDamage IN ('ja', 'nein')
GROUP BY brand
HAVING COUNT(*) >= 100
ORDER BY damage_discount_pct DESC
LIMIT 12;

-- ────────────────────────────────────────────────────────────────
-- QUERY 5: GROUPING SETS — Price Matrix by Fuel Type × Gearbox
-- Business Question: How do fuel & gearbox together influence price?
-- Technique: Cross-dimensional aggregation with subtotals
-- ────────────────────────────────────────────────────────────────
SELECT
    COALESCE(fuelType, 'ALL FUELS')        AS fuel_type,
    COALESCE(gearbox,  'ALL GEARBOXES')    AS gearbox,
    COUNT(*)                               AS listings,
    ROUND(AVG(price_clean), 0)             AS avg_price,
    ROUND(MEDIAN(price_clean), 0)          AS median_price
FROM autos
WHERE fuelType IN ('benzin','diesel','elektro','hybrid')
  AND gearbox IN ('manuell','automatik')
GROUP BY GROUPING SETS (
    (fuelType, gearbox),
    (fuelType),
    (gearbox),
    ()
)
ORDER BY fuel_type NULLS LAST, gearbox NULLS LAST;

-- ────────────────────────────────────────────────────────────────
-- QUERY 6: WINDOW — Year-over-Year Price Trend with LAG
-- Business Question: How has the median listing price changed year-on-year?
-- Technique: LAG() window function for period-over-period comparison
-- ────────────────────────────────────────────────────────────────
WITH yearly AS (
    SELECT
        yearOfRegistration                  AS reg_year,
        COUNT(*)                            AS listings,
        ROUND(AVG(price_clean), 0)          AS avg_price,
        ROUND(MEDIAN(price_clean), 0)       AS median_price
    FROM autos
    WHERE yearOfRegistration BETWEEN 2000 AND 2015
    GROUP BY yearOfRegistration
)
SELECT
    reg_year,
    listings,
    avg_price,
    median_price,
    LAG(median_price) OVER (ORDER BY reg_year)          AS prev_year_median,
    ROUND(
        (median_price - LAG(median_price) OVER (ORDER BY reg_year))
        * 100.0 / LAG(median_price) OVER (ORDER BY reg_year),
        1
    )                                                   AS yoy_change_pct
FROM yearly
ORDER BY reg_year;

-- ────────────────────────────────────────────────────────────────
-- QUERY 7: JOINS + SUBQUERY — Above/Below Average Listings per Brand
-- Business Question: Are a brand's listings generally above or below market price?
-- Technique: Correlated subquery / JOIN with aggregate
-- ────────────────────────────────────────────────────────────────
WITH market_avg AS (
    SELECT AVG(price_clean) AS overall_avg FROM autos
),
brand_stats AS (
    SELECT
        brand,
        COUNT(*) AS total,
        SUM(CASE WHEN price_clean > (SELECT overall_avg FROM market_avg) THEN 1 ELSE 0 END) AS above_avg_count,
        ROUND(AVG(price_clean), 0) AS brand_avg
    FROM autos
    GROUP BY brand
    HAVING COUNT(*) >= 200
)
SELECT
    b.brand,
    b.total,
    b.brand_avg,
    ROUND(m.overall_avg, 0)                                         AS market_avg,
    b.above_avg_count,
    ROUND(b.above_avg_count * 100.0 / b.total, 1)                  AS pct_above_market,
    ROUND(b.brand_avg - m.overall_avg, 0)                           AS price_vs_market
FROM brand_stats b
CROSS JOIN market_avg m
ORDER BY price_vs_market DESC;

-- ────────────────────────────────────────────────────────────────
-- QUERY 8: NTILE — Mileage Quartiles & Price Analysis
-- Business Question: How do mileage brackets affect resale value?
-- Technique: NTILE() window function
-- ────────────────────────────────────────────────────────────────
WITH mileage_quartiles AS (
    SELECT *,
        NTILE(4) OVER (ORDER BY odometer_km)        AS mileage_quartile,
        CASE
            WHEN odometer_km < 50000  THEN 'Low  (<50k km)'
            WHEN odometer_km < 100000 THEN 'Mid  (50–100k km)'
            WHEN odometer_km < 150000 THEN 'High (100–150k km)'
            ELSE                           'Very High (>150k km)'
        END                                          AS mileage_bucket
    FROM autos
)
SELECT
    mileage_bucket,
    COUNT(*)                            AS listings,
    ROUND(AVG(price_clean), 0)          AS avg_price,
    ROUND(MEDIAN(price_clean), 0)       AS median_price,
    ROUND(AVG(car_age), 1)              AS avg_age,
    ROUND(AVG(powerPS), 0)              AS avg_power_ps
FROM mileage_quartiles
GROUP BY mileage_bucket
ORDER BY avg_price DESC;
