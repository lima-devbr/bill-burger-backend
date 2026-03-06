from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from typing import List

from app import models, schemas
from app.database import get_db

router = APIRouter(
    prefix="/products",
    tags=["Products"]
)

@router.get("", response_model=List[schemas.Product])
def get_products(db: Session = Depends(get_db)):
    products = db.query(models.Product).all()
    return products

@router.post("", response_model=schemas.Product, status_code=status.HTTP_201_CREATED)
def add_product(product: schemas.ProductCreate, db: Session = Depends(get_db)):
    # Preço já validado no schema (gt=0); arredondar para 2 decimais (padrão BR)
    price = round(float(product.price), 2)
    db_product = models.Product(name=product.name.strip(), price=price)
    
    try:
        db.add(db_product)
        db.commit()
        db.refresh(db_product)
        return db_product
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Product with this name already exists")

@router.put("/{product_id}", response_model=schemas.Product)
def update_product(product_id: int, product_update: schemas.ProductUpdate, db: Session = Depends(get_db)):
    db_product = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not db_product:
        raise HTTPException(status_code=404, detail="Product not found")

    update_data = product_update.dict(exclude_unset=True)
    if "price" in update_data:
        p = update_data["price"]
        if p <= 0:
            raise HTTPException(status_code=400, detail="Preço deve ser maior que zero")
        update_data["price"] = round(float(p), 2)
    if "name" in update_data:
        name = update_data["name"].strip()
        if not name:
            raise HTTPException(status_code=400, detail="Nome do produto não pode ser vazio")
        update_data["name"] = name

    for key, value in update_data.items():
        setattr(db_product, key, value)
        
    try:
        db.commit()
        db.refresh(db_product)
        return db_product
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Product with this name already exists")

@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(product_id: int, db: Session = Depends(get_db)):
    db_product = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not db_product:
        raise HTTPException(status_code=404, detail="Product not found")
        
    db.delete(db_product)
    db.commit()
    return None
