SELECT
    inv_item_sk,
    SUM(inv_quantity_on_hand) AS total_quantity
FROM inventory
WHERE inv_quantity_on_hand > 50
GROUP BY inv_item_sk
ORDER BY total_quantity DESC;
