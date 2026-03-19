
import sys
import os

# Add backend to sys.path
sys.path.append('e:/Project/docker/hospital-erp-base/backend')

# Set up environment variables if necessary
os.environ['SQLALCHEMY_DATABASE_URI'] = 'postgresql+asyncpg://postgres:postgres@localhost:5432/hospital_erp'
os.environ['DEBUG'] = 'True'
os.environ['SECRET_KEY'] = 'test-secret'

try:
    print("Testing model registration via app.database package...")
    import app.database
    
    from app.core.database import Base
    
    print("Listing classes in Base metadata...")
    classes = list(Base.registry._class_registry.keys())
    for class_name in classes:
        print(f"Registered class: {class_name}")

    if "Hospital" not in classes:
        print("CRITICAL ERROR: Hospital not found in registry!")
    if "Department" not in classes:
        print("CRITICAL ERROR: Department not found in registry!")

    print("Checking for uninitialized mappers...")
    from sqlalchemy import inspect
    from app.domain.departments.models import Department
    
    try:
        inspect(Department)
        print("Department mapper initialized successfully")
    except Exception as e:
        print(f"MAPPER INITIALIZATION ERROR: {e}")
        import traceback
        traceback.print_exc()

except ImportError as e:
    print(f"IMPORT ERROR: {e}")
    import traceback
    traceback.print_exc()
except Exception as e:
    print(f"GENERAL ERROR: {e}")
    import traceback
    traceback.print_exc()
