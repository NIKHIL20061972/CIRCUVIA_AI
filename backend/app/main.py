from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Authentication
from app.routers.auth import router as auth_router

# Community management
from app.routers.communities import router as community_router

# Module 1: AI Smart Waste Segregation
from app.routers.waste import router as waste_router
from app.routers.waste_recovery import router as waste_recovery_router

# Module 2: Surplus Food Rescue
from app.routers.food import router as food_router
from app.routers.food_reservations import router as food_reservation_router

# Module 3: WaterLoop AI
from app.routers.water import router as water_router

# Module 4: Intelligent Resource Recovery
from app.routers.resource_facilities import router as resource_facility_router
from app.routers.resource_matching import router as resource_matching_router

# Module 5: Community Circular Exchange
from app.routers.resource_exchange import router as resource_exchange_router
from app.routers.exchange_transactions import router as exchange_transaction_router

# Module 6: Green Points and Rewards
from app.routers.green_points import router as green_points_router

# Module 7: Environmental Impact
from app.routers.environmental_impact import router as environmental_impact_router


app = FastAPI(
    title="CIRCUVIA AI API",
    description=(
        "AI-Powered Integrated Community "
        "Circular Resource Management Ecosystem"
    ),
    version="1.0.0"
)


# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Register API routers
app.include_router(auth_router)
app.include_router(community_router)

app.include_router(waste_router)
app.include_router(waste_recovery_router)

app.include_router(food_router)
app.include_router(food_reservation_router)

app.include_router(water_router)

app.include_router(resource_facility_router)
app.include_router(resource_matching_router)

app.include_router(resource_exchange_router)
app.include_router(exchange_transaction_router)

app.include_router(green_points_router)
app.include_router(environmental_impact_router)


@app.get("/")
def home():
    return {
        "message": "Welcome to CIRCUVIA AI!",
        "project": (
            "AI-Powered Integrated Community "
            "Circular Resource Management Ecosystem"
        ),
        "status": "Running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "CIRCUVIA AI"
    }
