-- Policies: trim whitespace, standardise case
CREATE TABLE policies AS
SELECT policy_id, year,
       UPPER(SUBSTR(TRIM(region),1,1)) || LOWER(SUBSTR(TRIM(region),2)) AS region,
       age_band, vehicle_type, exposure
FROM policies_raw;

-- Claims: dedupe, parse € amounts, standardise type, drop impossible rows
CREATE TABLE claims AS
WITH dedup AS (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY claim_id ORDER BY claim_id) AS rn FROM claims_raw
), parsed AS (
  SELECT claim_id, policy_id, policy_year,
         UPPER(SUBSTR(claim_type,1,1)) || LOWER(SUBSTR(claim_type,2)) AS claim_type,
         DATE(loss_date) AS loss_date, DATE(report_date) AS report_date,
         CAST(REPLACE(REPLACE(CAST(claim_amount AS TEXT),'€',''),',','') AS REAL) AS amount
  FROM dedup WHERE rn = 1
)
SELECT * FROM parsed
WHERE amount > 0                       -- removes zero and missing amounts
  AND report_date >= loss_date;        -- removes impossible dates
