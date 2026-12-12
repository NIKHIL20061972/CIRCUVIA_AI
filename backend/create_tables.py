
from app.database import Base, engine

# Authentication
from app.models.user import User

# Community management
from app.models.community import Community

# Module 1: AI Smart Waste Segregation
from app.models.waste import WasteClassification

# Module 2: Surplus Food Rescue
from app.models.food import FoodListing
from app.models.food_reservation import FoodReservation

# Module 3: WaterLoop AI
from app.models.water import WaterReading

# Module 4: Intelligent Resource Recovery
from app.models.resource_facility import ResourceFacility

# Module 5: Community Circular Exchange
from app.models.resource_listing import ResourceListing
from app.models.exchange_transaction import ExchangeTransaction

# Module 6: Green Points and Rewards
from app.models.green_points import GreenPointTransaction

# Module 7: Environmental Impact
from app.models.environmental_impact import EnvironmentalImpact

# Waste Recovery verification
from app.models.waste_recovery import WasteRecovery


# Create all database tables
Base.metadata.create_all(bind=engine)


print("\nSUCCESS: CIRCUVIA AI database tables created!")

print("\nCreated tables:")
print("- users")
print("- communities")
print("- waste_classifications")
print("- food_listings")
print("- food_reservations")
print("- water_readings")
print("- resource_facilities")
print("- resource_listings")
print("- exchange_transactions")
print("- green_point_transactions")
print("- environmental_impacts")
print("- waste_recoveries")
