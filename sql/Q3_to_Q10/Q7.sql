SELECT
    i.i_item_sk,
    i.i_item_id,
    inv.inv_quantity_on_hand
FROM inventory inv
JOIN item i
    ON inv.inv_item_sk = i.i_item_sk
WHERE inv.inv_quantity_on_hand < 10
ORDER BY
    inv.inv_quantity_on_hand ASC,
    inv.inv_date_sk ASC,
    inv.inv_item_sk ASC,
    inv.inv_warehouse_sk ASC
LIMIT 1000;
