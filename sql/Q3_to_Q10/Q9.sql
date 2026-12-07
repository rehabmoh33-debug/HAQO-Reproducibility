SELECT
    d.d_year,
    p.p_promo_name,
    SUM(cs.cs_sales_price) AS total_sales
FROM catalog_sales cs
JOIN date_dim d
    ON cs.cs_sold_date_sk = d.d_date_sk
JOIN promotion p
    ON cs.cs_promo_sk = p.p_promo_sk
WHERE d.d_year BETWEEN 2000 AND 2002
GROUP BY d.d_year, p.p_promo_name
ORDER BY total_sales DESC;
