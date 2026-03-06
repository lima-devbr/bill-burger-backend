from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta
from typing import List

from app import models, schemas
from app.database import get_db

router = APIRouter(
    prefix="/reports",
    tags=["Reports"]
)

@router.get("/sales", response_model=schemas.SalesReport)
def get_sales_report(
    period: str = Query("all", description="Period: all, today, week, month"),
    db: Session = Depends(get_db)
):
    query = db.query(models.Order)
    
    now = datetime.now()
    if period == "today":
        start_date = now.replace(hour=0, minute=0, second=0, microsecond=0)
        query = query.filter(models.Order.created_at >= start_date)
    elif period == "week":
        start_date = now.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=7)
        query = query.filter(models.Order.created_at >= start_date)
    elif period == "month":
        # Simplified: last 30 days or beginning of current month? Let's use 30 days for simplicity
        start_date = now.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=30)
        query = query.filter(models.Order.created_at >= start_date)
    
    orders = query.all()

    total_sales = sum(o.total_price for o in orders)
    total_orders = len(orders)
    average_order_value = total_sales / total_orders if total_orders > 0 else 0.0
    highest_order_value = max((o.total_price for o in orders), default=0.0)
    
    order_type_dist = {}
    payment_method_dist = {}
    
    for o in orders:
        order_type_dist[o.order_type] = order_type_dist.get(o.order_type, 0) + 1
        payment_method_dist[o.payment_method] = payment_method_dist.get(o.payment_method, 0) + 1
        
    recent_orders = sorted(orders, key=lambda o: o.created_at, reverse=True)[:5]
    
    return schemas.SalesReport(
        total_sales=total_sales,
        total_orders=total_orders,
        average_order_value=average_order_value,
        highest_order_value=highest_order_value,
        order_type_distribution=order_type_dist,
        payment_method_distribution=payment_method_dist,
        recent_orders=recent_orders
    )
