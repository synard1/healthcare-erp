#!/usr/bin/env python3
"""
Simple CLI script to create hospital admin users.

Usage:
    # Create hospital admin
    python scripts/create_hospital_admin.py --email admin@rs希望Kita.id --password "password123" --name "Ahmad Admin" --hospital "RS Harapan Kita" --code RSHK
    
    # Or use shorthand
    python scripts/create_hospital_admin.py -e admin@rs希望Kita.id -p "password123" -n "Ahmad Admin" -h "RS Harapan Kita" -c RSHK
"""

import asyncio
import argparse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine
from app.core.config import settings
from app.core.database import async_session_maker
from app.core.security import get_password_hash
from app.domain.tenants.models import Hospital
from app.domain.users.models import User
from app.domain.rbac.models import Role

async def create_hospital_admin(email: str, password: str, full_name: str, hospital_name: str, hospital_code: str):
    """Create a hospital admin user."""
    engine = create_async_engine(settings.SQLALCHEMY_DATABASE_URI, echo=False)
    
    async with async_session_maker() as session:
        # Check if hospital exists
        result = await session.execute(
            select(Hospital).filter(Hospital.code == hospital_code)
        )
        hospital = result.scalar_one_or_none()
        
        if not hospital:
            hospital = Hospital(
                name=hospital_name,
                code=hospital_code,
                is_active=True
            )
            session.add(hospital)
            await session.commit()
            await session.refresh(hospital)
            print(f"[OK] Hospital created: {hospital_name} ({hospital_code})")
        else:
            print(f"[OK] Hospital exists: {hospital_name} ({hospital_code})")
        
        # Get admin role
        result = await session.execute(select(Role).filter(Role.name == "admin"))
        admin_role = result.scalar_one_or_none()
        
        if not admin_role:
            print("[ERROR] Admin role not found. Run init_db.py first.")
            return
        
        # Check if user exists
        result = await session.execute(select(User).filter(User.email == email))
        existing_user = result.scalar_one_or_none()
        
        if existing_user:
            existing_user.hospital_id = hospital.id
            if admin_role not in existing_user.roles:
                existing_user.roles.append(admin_role)
            await session.commit()
            print(f"[OK] User updated: {email}")
        else:
            user = User(
                email=email,
                hashed_password=get_password_hash(password),
                full_name=full_name,
                hospital_id=hospital.id,
                is_active=True
            )
            user.roles.append(admin_role)
            session.add(user)
            await session.commit()
            print(f"[OK] User created: {email}")
        
        print(f"\n{'='*50}")
        print(f"  Email:     {email}")
        print(f"  Password:  {password}")
        print(f"  Name:      {full_name}")
        print(f"  Hospital:  {hospital_name}")
        print(f"  Code:      {hospital_code}")
        print(f"{'='*50}")
    
    await engine.dispose()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Create hospital admin user')
    parser.add_argument('-e', '--email', required=True, help='Admin email')
    parser.add_argument('-p', '--password', required=True, help='Admin password')
    parser.add_argument('-n', '--name', required=True, help='Full name')
    parser.add_argument('-h', '--hospital', required=True, help='Hospital name')
    parser.add_argument('-c', '--code', required=True, help='Hospital code')
    
    args = parser.parse_args()
    
    asyncio.run(create_hospital_admin(
        args.email, 
        args.password, 
        args.name, 
        args.hospital, 
        args.code
    ))
