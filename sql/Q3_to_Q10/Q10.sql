SELECT
    d.d_year,
    r.r_reason_desc,
    SUM(sr.sr_return_amt) AS total_return
FROM store_returns sr
JOIN date_dim d
    ON sr.sr_returned_date_sk = d.d_date_sk
JOIN reason r
    ON sr.sr_reason_sk = r.r_reason_sk
WHERE d.d_year BETWEEN 2000 AND 2002
GROUP BY d.d_year, r.r_reason_desc
ORDER BY total_return DESC;
