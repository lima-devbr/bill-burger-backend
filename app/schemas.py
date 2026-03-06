from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

# --- Product Schemas ---
class ProductBase(BaseModel):
    name: str = Field(..., min_length=1, strip_whitespace=True)
    price: float = Field(..., gt=0, description="Preço deve ser maior que zero")

class ProductCreate(ProductBase):
    pass

class ProductUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, strip_whitespace=True)
    price: Optional[float] = Field(None, gt=0)

class Product(ProductBase):
    id: int

    class Config:
        from_attributes = True

# --- Client Schemas ---
class ClientBase(BaseModel):
    name: str = Field(..., min_length=1, strip_whitespace=True)
    phone: Optional[str] = None
    address: Optional[str] = None

class ClientCreate(ClientBase):
    pass

class ClientUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, strip_whitespace=True)
    phone: Optional[str] = None
    address: Optional[str] = None

class Client(ClientBase):
    id: int

    class Config:
        from_attributes = True

# --- Order Item Schemas ---
class OrderItemBase(BaseModel):
    product_id: int
    quantity: int = Field(gt=0, description="Quantity must be greater than 0")

class OrderItemCreate(OrderItemBase):
    pass

class OrderItemResponse(OrderItemBase):
    product_name: str
    price: float

    class Config:
        from_attributes = True

# --- Order Schemas ---
class OrderBase(BaseModel):
    client_id: int
    order_type: str
    payment_method: str

class OrderCreate(OrderBase):
    items: List[OrderItemCreate] = Field(min_items=1)

class OrderStatusUpdate(BaseModel):
    status: str

class Order(OrderBase):
    id: int
    total_price: float
    status: str
    created_at: datetime
    client: Optional[Client] = None
    items: List[OrderItemResponse] = []

    class Config:
        from_attributes = True

# --- Report Schemas ---
class SalesReport(BaseModel):
    total_sales: float
    total_orders: int
    average_order_value: float
    highest_order_value: float
    order_type_distribution: dict[str, int]
    payment_method_distribution: dict[str, int]
    recent_orders: List[Order]

