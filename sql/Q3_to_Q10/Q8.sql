SELECT
    d.d_year,
    w.web_name,
    SUM(ws.ws_net_paid) AS total_revenue
FROM web_sales ws
JOIN date_dim d
    ON ws.ws_sold_date_sk = d.d_date_sk
JOIN web_site w
    ON ws.ws_web_site_sk = w.web_site_sk
WHERE d.d_year BETWEEN 2000 AND 2002
GROUP BY d.d_year, w.web_name
ORDER BY total_revenue DESC;
