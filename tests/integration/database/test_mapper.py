
import sys
import os

# Add backend to sys.path
sys.path.append('e:/Project/docker/hospital-erp-base/backend')

# Set up environment variables if necessary
os.environ['SQLALCHEMY_DATABASE_URI'] = 'postgresql+asyncpg://postgres:postgres@localhost:5432/hospital_erp'
os.environ['DEBUG'] = 'True'
os.environ['SECRET_KEY'] = 'test-secret'

try:
    print("Testing app.core.database.Base and model registration...")
    from app.core.database import Base
    
    print("Importing Hospital model from app.domain.tenants.models...")
    from app.domain.tenants.models import Hospital
    print(f"Hospital imported (tablename: {getattr(Hospital, '__tablename__', 'MISSING')})")
    
    print("Importing Department model from app.domain.departments.models...")
    from app.domain.departments.models import Department
    print(f"Department imported (tablename: {getattr(Department, '__tablename__', 'MISSING')})")
    
    print("Listing classes in Base metadata...")
    for class_name in Base.registry._class_registry:
        print(f"Registered class: {class_name}")

    print("Checking for uninitialized mappers...")
    from sqlalchemy import inspect
    # This should trigger the mapping if it hasn't happened yet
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
