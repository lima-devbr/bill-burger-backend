from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from typing import List
import json

from app import models, schemas
from app.database import get_db

router = APIRouter(
    prefix="/orders",
    tags=["Orders"]
)

@router.post("", response_model=schemas.Order, status_code=status.HTTP_201_CREATED)
def create_order(order_data: schemas.OrderCreate, db: Session = Depends(get_db)):
    # Validate order type
    if order_data.order_type not in ['retirada', 'entrega']:
        raise HTTPException(status_code=400, detail='order_type must be "retirada" or "entrega"')
    
    # Check client
    client = db.query(models.Client).filter(models.Client.id == order_data.client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail=f"Client with ID {order_data.client_id} not found")
    
    if order_data.order_type == 'entrega' and not client.address:
        raise HTTPException(status_code=400, detail='Client address is required for delivery orders')
    
    # Calculate total and check products
    total_price = 0.0
    db_items = []
    
    for item in order_data.items:
        product = db.query(models.Product).filter(models.Product.id == item.product_id).first()
        if not product:
            raise HTTPException(status_code=404, detail=f"Product with ID {item.product_id} not found")
        total_price += product.price * item.quantity
        
        # We manually construct response format for later
        db_items.append({
            "product_id": item.product_id,
            "quantity": item.quantity,
            "product_name": product.name,
            "price": product.price
        })

    try:
        new_order = models.Order(
            client_id=order_data.client_id,
            order_type=order_data.order_type,
            payment_method=order_data.payment_method,
            total_price=total_price
        )
        db.add(new_order)
        db.flush()
        
        for item in order_data.items:
            order_item = models.OrderItem(
                order_id=new_order.id,
                product_id=item.product_id,
                quantity=item.quantity
            )
            db.add(order_item)
            
        db.commit()
        db.refresh(new_order)
        
        # Attach client manually for response parsing if needed, but relationship handles it mostly
        response_order = schemas.Order.from_orm(new_order)
        # Customizing items list because response expects product_name and price
        response_order.items = [schemas.OrderItemResponse(**db_item) for db_item in db_items]
        
        return response_order
        
    except IntegrityError as e:
        db.rollback()
        raise HTTPException(status_code=400, detail="Database integrity error")
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

def _format_order(order: models.Order, db: Session) -> dict:
    # A helper to shape the output exactly like the old app.py and schemas for Flutter
    items_data = []
    for item in order.items:
        items_data.append(schemas.OrderItemResponse(
            product_id=item.product_id,
            quantity=item.quantity,
            product_name=item.product.name if item.product else 'Unknown',
            price=item.product.price if item.product else 0.0
        ))
        
    response = schemas.Order.from_orm(order)
    response.items = items_data
    return response

@router.get("", response_model=List[schemas.Order])
def get_orders(db: Session = Depends(get_db)):
    orders = db.query(models.Order).all()
    return [_format_order(o, db) for o in orders]

@router.get("/{order_id}", response_model=schemas.Order)
def get_order(order_id: int, db: Session = Depends(get_db)):
    order = db.query(models.Order).filter(models.Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
        
    return _format_order(order, db)

@router.put("/{order_id}/status")
def update_order_status(order_id: int, status_update: schemas.OrderStatusUpdate, db: Session = Depends(get_db)):
    order = db.query(models.Order).filter(models.Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
        
    valid_statuses = ['pending', 'preparing', 'ready', 'delivered', 'cancelled']
    if status_update.status not in valid_statuses:
        raise HTTPException(status_code=400, detail="Invalid status provided.")
        
    order.status = status_update.status
    db.commit()
    
    return {"message": f"Order {order_id} status updated to {status_update.status}!"}
