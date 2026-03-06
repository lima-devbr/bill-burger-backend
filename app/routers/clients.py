from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app import models, schemas
from app.database import get_db

router = APIRouter(
    prefix="/clients",
    tags=["Clients"]
)

@router.get("", response_model=List[schemas.Client])
def get_clients(db: Session = Depends(get_db)):
    clients = db.query(models.Client).all()
    return clients

@router.post("", response_model=schemas.Client, status_code=status.HTTP_201_CREATED)
def add_client(client: schemas.ClientCreate, db: Session = Depends(get_db)):
    name = client.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="Nome do cliente não pode ser vazio")
    db_client = models.Client(name=name, phone=client.phone, address=client.address)
    db.add(db_client)
    db.commit()
    db.refresh(db_client)
    return db_client

@router.put("/{client_id}", response_model=schemas.Client)
def update_client(client_id: int, client_update: schemas.ClientUpdate, db: Session = Depends(get_db)):
    db_client = db.query(models.Client).filter(models.Client.id == client_id).first()
    if not db_client:
        raise HTTPException(status_code=404, detail="Client not found")

    update_data = client_update.dict(exclude_unset=True)
    if "name" in update_data:
        name = update_data["name"].strip()
        if not name:
            raise HTTPException(status_code=400, detail="Nome do cliente não pode ser vazio")
        update_data["name"] = name
    for key, value in update_data.items():
        setattr(db_client, key, value)
        
    db.commit()
    db.refresh(db_client)
    return db_client

@router.delete("/{client_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_client(client_id: int, db: Session = Depends(get_db)):
    db_client = db.query(models.Client).filter(models.Client.id == client_id).first()
    if not db_client:
        raise HTTPException(status_code=404, detail="Client not found")
        
    db.delete(db_client)
    db.commit()
    return None
