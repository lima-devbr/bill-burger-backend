from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app import models
from app.database import engine
from app.routers import products, clients, orders, reports

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Gestor de Pedidos API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(products.router)
app.include_router(clients.router)
app.include_router(orders.router)
app.include_router(reports.router)

@app.get("/")
def hello_world():
    return {"message": "Gestor de Pedidos API", "status": "running"}
