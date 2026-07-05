from fastapi import FastAPI, HTTPException, Query, status
from pydantic import BaseModel, Field
from enum import Enum

app = FastAPI()

assets = [
    {"id": 1, "serial_number": "SN-MAC-01", "model": "MacBook Pro M3", "stock_available": 5, "status": "READY"},
    {"id": 2, "serial_number": "SN-DELL-02", "model": "Dell UltraSharp 27", "stock_available": 10, "status": "READY"},
    {"id": 3, "serial_number": "SN-THINK-03", "model": "ThinkPad X1 Carbon", "stock_available": 0, "status": "REPAIRING"}
]

allocations = [
    {
        "id": 1,
        "asset_id": 1,
        "employee_email": "dev.nguyen@company.com",
        "allocated_quantity": 1,
        "start_date": "2026-07-01",
        "duration_months": 12
    }
]

class AssetStatus(str, Enum):
    READY = "READY"
    ALLOCATED = "ALLOCATED"
    REPAIRING = "REPAIRING"
    SCRAPPED = "SCRAPPED"

class AssetSchema(BaseModel):
    serial_number: str
    model: str = Field(..., min_length=2, max_length=255)
    stock_available: int = Field(..., ge=0)
    status: AssetStatus

class AllocationSchema(BaseModel):
    asset_id: int
    employee_email: str
    allocated_quantity: int = Field(..., gt=0)
    start_date: str
    duration_months: int = Field(..., ge=1, le=12)

@app.post("/assets", status_code=status.HTTP_201_CREATED)
def create_asset(asset: AssetSchema):
    if next((a for a in assets if a["serial_number"].lower() == asset.serial_number.lower()), None):
        raise HTTPException(status_code=409, detail="Serial number already exists")
    new_asset = {
        "id": len(assets) + 1,
        "serial_number": asset.serial_number,
        "model": asset.model,
        "stock_available": asset.stock_available,
        "status": asset.status
    }
    assets.append(new_asset)
    return {
        "message": "Create asset successfully",
        "data": new_asset
    }

@app.get("/assets")
def get_assets(
    keyword: str | None = Query(None),
    status: AssetStatus | None = Query(None),
    min_stock: int | None = Query(None)
):
    result = assets
    if keyword:
        result = [
            a for a in result
            if keyword.lower() in a["serial_number"].lower()
            or keyword.lower() in a["model"].lower()
        ]
    if status:
        result = [a for a in result if a["status"] == status]
    if min_stock is not None:
        result = [a for a in result if a["stock_available"] >= min_stock]
    return {
        "message": "Get assets successfully",
        "data": result
    }

@app.get("/assets/{asset_id}")
def get_asset(asset_id: int):
    asset = next((a for a in assets if a["id"] == asset_id), None)
    if asset is None:
        raise HTTPException(status_code=404, detail="Asset not found")
    return {
        "message": "Get asset successfully",
        "data": asset
    }

@app.put("/assets/{asset_id}")
def update_asset(asset_id: int, payload: AssetSchema):
    asset = next((a for a in assets if a["id"] == asset_id), None)
    if asset is None:
        raise HTTPException(status_code=404, detail="Asset not found")
    duplicate = next(
        (
            a for a in assets
            if a["serial_number"].lower() == payload.serial_number.lower()
            and a["id"] != asset_id
        ),
        None
    )
    if duplicate:
        raise HTTPException(status_code=409, detail="Serial number already exists")
    asset.update(payload.model_dump())
    asset["id"] = asset_id
    return {
        "message": "Update asset successfully",
        "data": asset
    }

@app.delete("/assets/{asset_id}")
def delete_asset(asset_id: int):
    asset = next((a for a in assets if a["id"] == asset_id), None)
    if asset is None:
        raise HTTPException(status_code=404, detail="Asset not found")
    assets.remove(asset)
    return {
        "message": "Delete asset successfully"
    }

@app.post("/allocations", status_code=status.HTTP_201_CREATED)
def create_allocation(allocation: AllocationSchema):
    asset = next((a for a in assets if a["id"] == allocation.asset_id), None)
    if asset is None:
        raise HTTPException(status_code=404, detail="Asset not found")
    if asset["status"] != AssetStatus.READY:
        raise HTTPException(status_code=400, detail="Asset is not ready")
    if allocation.allocated_quantity > asset["stock_available"]:
        raise HTTPException(status_code=400, detail="Allocated quantity exceeds stock")
    asset["stock_available"] -= allocation.allocated_quantity
    if asset["stock_available"] == 0:
        asset["status"] = AssetStatus.ALLOCATED
    new_allocation = {
        "id": len(allocations) + 1,
        **allocation.model_dump()
    }
    allocations.append(new_allocation)
    return {
        "message": "Allocation created successfully",
        "data": new_allocation
    }

@app.get("/allocations")
def get_allocations():
    return {
        "message": "Get allocations successfully",
        "data": allocations
    }