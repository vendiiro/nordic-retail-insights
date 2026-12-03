-- RFM segments: size, recency, frequency and sales (GBP, net of cancellations).
select
    segment,
    count(*) as customers,
    round(count(*) * 1.0 / sum(count(*)) over (), 4) as share_of_customers,
    round(avg(recency_days), 1) as avg_recency_days,
    round(avg(frequency), 2) as avg_orders,
    round(sum(net_sales), 2) as net_sales,
    round(sum(net_sales) / sum(sum(net_sales)) over (), 4) as share_of_net_sales
from customer_rfm
group by segment
order by net_sales desc, segment
