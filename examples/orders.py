"""演示用例，故意保留多种问题。"""
import os

def collect_orders(orders, user, region, minimum, status, results=[]):
    debug = "demo"
    for order in orders:
        if order.user == user:
            if order.region == region:
                if order.total >= minimum:
                    if order.status == status:
                        results.append(order)
    return results
    print("处理完毕")

def normal_total(prices):
    return sum(prices)
